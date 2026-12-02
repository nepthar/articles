from text import collect_poetry, collect_prose
from elements import BreakElement, InvalidElement, MetadataElement, CommentElement, TitleElement, ParagraphElement, BlockElement, ListElement, UnknownElement
from framing import EmptyFrame, InvalidFrame, MetadataFrame, CommentFrame, TitleFrame, ParagraphFrame, BlockFrame, ListFrame
from misc import KeyValue
from directives import is_prose

import logging
import re

logger = logging.getLogger(__name__)


class Decoder:
  """
  This class converts a frame into zero or more elements. Decoders
  should be 1:N with frames - that is, each frame has exactly 1 decoder.
  Without overriding `decode`, it provides a simple way with some sane
  defaults
  """

  FrameClass = None
  ElementClass = InvalidElement
  Collector = collect_poetry

  def mk_element(self, frame, spans):
    return self.ElementClass(spans)

  def decode(self, frame):
    # Collector otherwise tries call this with self as the first arg.
    spans = self.Collector.__func__(frame.lines)
    return [self.mk_element(frame, spans)]


class EmptyDecoder(Decoder):
  FrameClass = EmptyFrame

  def decode(self, frame):
    return [BreakElement(empty_count=frame.empty_count)]


class InvalidDecoder(Decoder):
  FrameClass = InvalidFrame
  ElementClass = InvalidElement


class MetadataDecoder(Decoder):
  FrameClass = MetadataFrame
  def decode(self, frame):
    d = {}
    for line in frame.lines:
      k, v = KeyValue.extract(line)
      if k:
        d[k] = v
    return [MetadataElement(d)]


class CommentDecoder(Decoder):
  FrameClass = CommentFrame
  ElementClass = CommentElement
  Collector = collect_prose


class TitleDecoder(Decoder):
  FrameClass = TitleFrame
  ElementClass = TitleElement


class ParagraphDecoder(Decoder):
  FrameClass = ParagraphFrame
  ElementClass = ParagraphElement
  Collector = collect_prose


class BlockDecoder(Decoder):
  FrameClass = BlockFrame
  DirectiveRegex = re.compile(r'^([\w]+):( (.*))?$')

  def decode(self, frame):
    spans = collect_poetry(frame.lines)
    directive = 'unknown'
    args = ()

    dmatch = self.DirectiveRegex.match(spans[0].text)
    if dmatch:
      (directive, _, args) = dmatch.groups()
      spans = spans[1:]
      if is_prose(directive):
        spans = collect_prose([s.text for s in spans])

    be = BlockElement(directive, args, spans)
    return [be]


class ListItemPattern:
    def __init__(self, name, regex, order_type):
        self.name = name
        self.regex = re.compile(f"^{regex}\\s+")
        self.order_type = order_type

    def number(self, marker):
        """Where this marker puts its item in the list: 3 for `3.`, `c.` or `iii.`."""
        text = marker.rstrip('.')
        if self.order_type in ('i', 'I'):
            return roman(text) or 1
        if self.order_type in ('a', 'A') and len(text) == 1:
            return ord(text.lower()) - ord('a') + 1
        if self.name == 'num':
            return int(text)
        return 1


Roman = re.compile(r"^(x{0,3})(ix|iv|v?i{0,3})$")


def roman(text):
    """The value of a roman numeral up to 39, or None if it isn't one."""
    text = text.lower()
    if not text or not Roman.match(text):
        return None
    values = {'i': 1, 'v': 5, 'x': 10}
    total = 0
    for ch, after in zip(text, text[1:] + ' '):
        v = values[ch]
        total += -v if values.get(after, 0) > v else v
    return total


# Sorted list of prefixes to look for which indicate a new list item
ItemPatterns = [
    ListItemPattern("lr", r"[ivx]+\.", "i"),
    ListItemPattern("ur", r"[IVX]+\.", "I"),
    ListItemPattern("lc", r"[a-z]{1,2}\.", "a"),
    ListItemPattern("uc", r"[A-Z]{1,2}\.", "A"),
    ListItemPattern("plus", r"\+", "1"),
    ListItemPattern("num", r"[0-9]{1,3}\.", "1"),
    ListItemPattern("dash", r"\-", None),
    ListItemPattern("star", r"\*", None),
    ListItemPattern("o", r"o", None),
]


def starts_list(pattern, match):
    """Whether this marker can begin a list of the pattern's kind."""
    if pattern.order_type not in ('i', 'I'):
        return True
    # `i.` and any longer numeral (`ii.`, `iv.`) are roman. A lone `v.` or
    # `x.` is a letter, as is `i.` when it follows `h.` in a lettered list:
    # list_items tries the list's own pattern before asking here.
    text = match.group().strip().rstrip('.')
    return roman(text) is not None and (len(text) > 1 or text in 'iI')


def find_marker(line):
    """The pattern whose list marker this line starts with, if any."""
    for p in ItemPatterns:
        match = p.regex.match(line)
        if match and starts_list(p, match):
            return p
    return None


class ListItem:
    def __init__(self, marker, pattern, at, first_line, new_list):
        self.marker = marker          # as written, e.g. "-" or "10."; '' if none
        self.pattern = pattern        # of the list this item is in
        self.at = at                  # index of its first line in the frame
        self.end = at                 # index of its last line
        self.lines = [first_line]     # its text, markers and indents removed
        self.new_list = new_list      # a different kind of marker: starts a new list


def list_items(lines):
    """
    The items in a list frame's lines, or None if the first line has no marker.
    This is the one reading of a list: the decoder builds elements from it and
    fmt rewrites from it.

    A line starting with a marker starts an item. A marker of a different kind
    also starts a new list, and so does a number that doesn't follow the one
    before it (repeating a number, as in `1. 1. 1.`, does not). Other lines continue the item above, unless a
    blank line came between: then they are an item of their own, with no
    marker.
    """
    pattern = find_marker(lines[0]) if lines else None
    if not pattern:
        return None

    items, current, last = [], None, 0
    for at, line in enumerate(lines):
        if not line:
            current = None
            continue

        match = pattern.regex.match(line)
        new_list = False
        if match and pattern.order_type in ('a', 'A') and items \
                and match.group().strip() in ('i.', 'I.') \
                and items[-1].marker not in ('h.', 'H.'):
            # `i.` in a lettered list is the letter only when it follows `h.`
            match = None
        if not match:
            other = find_marker(line)
            if other:
                pattern, match, new_list = other, other.regex.match(line), True

        if match:
            marker = line[:match.end()].strip()
            number = pattern.number(marker)
            if not new_list and items and pattern.order_type and number not in (last, last + 1):
                # `1. 2.` then `5.`: the numbers as written are kept, so the
                # jump starts a new list that begins at 5.
                new_list = True
            last = number
            current = ListItem(marker, pattern, at, line[match.end():], new_list)
            items.append(current)
        elif current:
            current.lines.append(line.strip())
            current.end = at
        else:
            current = ListItem('', pattern, at, line.strip(), False)
            items.append(current)
    return items


class ListDecoder(Decoder):
    """
    Converts a list frame to ordered or unordered lists. Future work could
    also include this handling "dictionary" type structures, where you have a
    list of term: definition pairs.
    """

    FrameClass = ListFrame

    def decode(self, frame):
        items = list_items(frame.lines)
        if items is None:
            return [InvalidElement(collect_poetry(frame.lines))]

        lists = []
        for item in items:
            if item.new_list or not lists:
                start = item.pattern.number(item.marker) if item.marker else 1
                lists.append(ListElement([], item.pattern.order_type, start=start))
                lists[-1].source = (frame.start + item.at, frame.start + item.end)
            l = lists[-1]
            l.items.append(collect_prose(item.lines))
            l.source = (l.source[0], frame.start + item.end)
        for l in lists:
            l.spans = [s for i in l.items for s in i]
        return lists


Decoders = {d.FrameClass: d for d in (c() for c in Decoder.__subclasses__())}


def decode(frame):
    """
    The elements a frame becomes, each knowing its source lines. A decoder
    that fails doesn't end the run: the frame becomes an InvalidElement that
    carries the error, so the tree and the diagnose page can show where.
    """
    end = frame.start + max(len(frame.lines), 1) - 1
    decoder = Decoders.get(frame.__class__)
    try:
        if decoder:
            elements = decoder.decode(frame)
        else:
            elements = [UnknownElement(collect_poetry(frame.lines))]
    except Exception as error:
        logger.warning("lines %s-%s could not be read: %s: %s",
                       frame.start, end, type(error).__name__, error)
        elements = [InvalidElement(collect_poetry(frame.lines), exception=error)]
    for e in elements:
        if not hasattr(e, 'source'):
            e.source = (frame.start, end)
    return elements

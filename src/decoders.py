from text import collect_poetry, collect_prose
from elements import BreakElement, InvalidElement, MetadataElement, CommentElement, TitleElement, ParagraphElement, BlockElement, ListElement, UnknownElement
from framing import EmptyFrame, InvalidFrame, MetadataFrame, CommentFrame, TitleFrame, ParagraphFrame, BlockFrame, ListFrame
from pipeline import Handler
from misc import KeyValue
from directives import is_prose

import re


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


# Sorted list of prefixes to look for which indicate a new list item
ItemPatterns = [
    ## TODO: Add roman numerals here
    ListItemPattern("lc", r"[a-z]{1,2}\.", "a"),
    ListItemPattern("uc", r"[A-Z]{1,2}\.", "A"),
    ListItemPattern("plus", r"\+", "1"),
    ListItemPattern("num", r"[0-9]{1,3}\.", "1"),
    ListItemPattern("dash", r"\-", None),
    ListItemPattern("star", r"\*", None),
    ListItemPattern("o", r"o", None),
]


def find_marker(line):
    """The pattern whose list marker this line starts with, if any."""
    return next((p for p in ItemPatterns if p.regex.match(line)), None)


class ListItem:
    def __init__(self, marker, order_type, first_line, new_list):
        self.marker = marker          # as written, e.g. "-" or "10."; '' if none
        self.order_type = order_type  # of the list this item is in
        self.lines = [first_line]     # its text, markers and indents removed
        self.new_list = new_list      # a different kind of marker: starts a new list


def list_items(lines):
    """
    The items in a list frame's lines, or None if the first line has no marker.
    This is the one reading of a list: the decoder builds elements from it and
    fmt rewrites from it.

    A line starting with a marker starts an item. A marker of a different kind
    also starts a new list. Other lines continue the item above, unless a
    blank line came between: then they are an item of their own, with no
    marker.
    """
    pattern = find_marker(lines[0]) if lines else None
    if not pattern:
        return None

    items, current = [], None
    for line in lines:
        if not line:
            current = None
            continue

        match = pattern.regex.match(line)
        new_list = False
        if not match:
            other = find_marker(line)
            if other:
                pattern, match, new_list = other, other.regex.match(line), True

        if match:
            current = ListItem(line[:match.end()].strip(), pattern.order_type,
                               line[match.end():], new_list)
            items.append(current)
        elif current:
            current.lines.append(line.strip())
        else:
            current = ListItem('', pattern.order_type, line.strip(), False)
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
                lists.append(ListElement([], order_type=item.order_type))
            lists[-1].items.append(collect_prose(item.lines))
        for l in lists:
            l.spans = [s for i in l.items for s in i]
        return lists


class FrameDecoder(Handler):
  """ Convert raw frames into document elements """
  def __init__(self, decoders=list()):
    decs = [dClass() for dClass in Decoder.__subclasses__()]
    self.decoders = {d.FrameClass: d for d in decs}

    for d in decoders:
      self.decoders[d.FrameClass] = d

  def handle(self, frame):
    # Dispatch based on frame
    dec = self.decoders.get(frame.__class__)

    # TODO: Try/Catch -> invalid frame
    if dec:
      elements = dec.decode(frame)
    else:
      elements = [UnknownElement(collect_poetry(frame.lines))]
    end = frame.start + max(len(frame.lines), 1) - 1
    for e in elements:
      e.source = (frame.start, end)
    return elements

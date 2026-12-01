from text import collect_poetry, collect_prose
from elements import BreakElement, InvalidElement, MetadataElement, CommentElement, TitleElement, ParagraphElement, BlockElement, ListElement, UnknownElement
from framing import EmptyFrame, InvalidFrame, MetadataFrame, CommentFrame, TitleFrame, ParagraphFrame, BlockFrame, ListFrame
from pipeline import Handler
from misc import KeyValue, dmsg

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


class BreakDecoder(Decoder):
  FrameClass = BreakElement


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
      if directive == 'note':
        spans = collect_prose([s.text for s in spans])

    be = BlockElement(directive, args, spans)
    return [be]


class ListItemPattern:
    def __init__(self, name, regex, order_type):
        self.name = name
        self.regex = re.compile(f"^{regex}\\s+")
        self.order_type = order_type


class ListDecoder(Decoder):
    """
    Converts a list frame to either an ordered or unordered list. Future
    work could also include this handling "dictionary" type structures,
    where you have a list of term: definition pairs.
    """

    FrameClass = ListFrame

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

    @staticmethod
    def to_regex(part):
        return re.compile(r"^" + part + r"\s+")

    def __init__(self, patterns=None):
        self.patterns = patterns or self.ItemPatterns
        self._reset()

    def _reset(self):
        self.current_item = []
        self.items = []

    def _finish_item(self):
        if self.current_item:
            self.items.append(collect_prose(self.current_item))
            self.current_item = []

    def _find_item_pattern(self, line):
        return next((p for p in self.patterns if p.regex.match(line)), None)

    def decode(self, frame):
        if not frame.lines:
            return [InvalidElement("Empty list frame")]

        self._reset()
        pattern = self._find_item_pattern(frame.lines[0])

        if not pattern:
            return [InvalidElement(collect_poetry(frame.lines))]

        lists = []
        for line in frame.lines:
            if not line:
                self._finish_item()
                continue

            match = pattern.regex.match(line)
            other = None if match else self._find_item_pattern(line)
            if other:
                # A different marker starts a new list.
                self._finish_item()
                lists.append(ListElement(self.items, order_type=pattern.order_type))
                self.items = []
                pattern = other
                match = pattern.regex.match(line)

            if match:
                self._finish_item()
                self.current_item.append(line[match.end() :])
            else:
                self.current_item.append(line.strip())

        self._finish_item()
        lists.append(ListElement(self.items, order_type=pattern.order_type))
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

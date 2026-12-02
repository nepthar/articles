class Element:
  """ An Element is the Articles representation of bits of a document.
      It typically mirrors HTML/CSS concepts - tags, for instance
  """

  PreviewLength = 8

  # The margin notes that hang on this element, once the Article is built.
  margin_notes = ()

  def __init__(self, spans, **kwargs):
    assert(isinstance(spans, list))
    self.spans = spans
    self.attrs = kwargs

  def preview(self):
    if not self.spans:
      return ''
    else:
      pv = self.spans[0].text[:self.PreviewLength]
      return f"\"{pv}..\""

  def debug(self):
    ret = [self.__str__()]
    ret.extend(f" |{s.text}" for s in self.spans)
    return '\n'.join(ret)

  def __eq__(self, other):
    return type(self) == type(other) and self.spans == other.spans

  def __str__(self):
    return f'{self.__class__.__name__}({self.preview()})'

  def __repr__(self):
    return f'<{self.__class__.__name__} {self.preview()}>'

  def text(self):
    return ''.join(s.text for s in self.spans)


class BreakElement(Element):
  def __init__(self, **kwargs):
    super().__init__([], **kwargs)


class InvalidElement(Element):

  def __init__(self, spans, **kwargs):
    super().__init__(spans, **kwargs)
    self.exception = kwargs.get('exception')


class UnknownElement(Element):
  pass


class BlockElement(Element):
  # For a `note:` block, once the Article is built: its [label] if it has
  # one, 'sidenote' or 'margin', and the element a margin note hangs on (None
  # if it stands alone).
  label = None
  placement = None
  anchor = None

  def __init__(self, directive, args, spans, **kwargs):
    super().__init__(spans, **kwargs)
    self.directive = directive
    self.args = args

  def __eq__(self, other):
    return super().__eq__(other) and self.directive == other.directive \
        and self.args == other.args


class MetadataElement(Element):
  def __init__(self, md):
    super().__init__([])
    self.attrs = md


class CommentElement(Element):
  pass


class TitleElement(Element):
  def __init__(self, spans, level=1, **kwargs):
    super().__init__(spans, **kwargs)
    self.level = level

  def __eq__(self, other):
    return super().__eq__(other) and self.level == other.level

  def __str__(self):
    return f"TitleElement(lvl={self.level})"


class ParagraphElement(Element):
  pass


class ListElement(Element):
  Kinds = {None: 'bullets', '1': 'numbered', 'a': 'lettered a.', 'A': 'lettered A.',
           'i': 'roman i.', 'I': 'roman I.'}

  def __init__(self, items, order_type, start=1, **kwargs):
    spans = []
    for i in items:
      spans.extend(i)
    super().__init__(spans)
    self.order_type = order_type
    self.start = start
    self.items = items

  def __eq__(self, other):
    return type(self) == type(other) and self.items == other.items \
        and self.order_type == other.order_type and self.start == other.start

  def ordered(self):
    return self.order_type is not None

  def kind(self):
    """What sort of list this is, in words."""
    name = self.Kinds.get(self.order_type, self.order_type)
    return name if self.start == 1 else f"{name}, from {self.start}"

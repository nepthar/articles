from pipeline import Handler
from elements import MetadataElement, BreakElement, TitleElement, ListElement
from text import NoopStyleizer


class Section:
  def __init__(self):
    self.elements = []

  def __eq__(self, other):
    return isinstance(other, Section) and self.elements == other.elements

  def __repr__(self):
    if self.elements:
      return f'<Section {self.elements[0].preview()}>'


class Article:
  def __init__(self, meta, sections):
    self.meta = meta
    self.sections = sections

  def __eq__(self, other):
    return isinstance(other, Article) and self.meta == other.meta \
        and self.sections == other.sections

  @property
  def title(self):
    return self.meta.get('article') or self.meta.get('title', 'Untitled Article')


class ArticleBuilder(Handler):

  def __init__(self, stylizer=None):
    self.sections = []
    self.section = Section()
    self.md = {}
    self.stylizer = stylizer if stylizer is not None else NoopStyleizer()

  def handle(self, e):
    if isinstance(e, MetadataElement):
      self.md = e.attrs
    elif isinstance(e, BreakElement):
      self.finish_section()
    else:
      # Apply styling to the element's spans
      if e.spans and getattr(e, 'directive', 'note') == 'note':
        styled_spans = []
        for span in e.spans:
          styled_spans.extend(self.stylizer.apply(span))
        e.spans = styled_spans
        
      # For list elements, apply styling to each item's spans
      if isinstance(e, ListElement) and hasattr(e, 'items'):
        for i, item_spans in enumerate(e.items):
          styled_item_spans = []
          for span in item_spans:
            styled_item_spans.extend(self.stylizer.apply(span))
          e.items[i] = styled_item_spans
          
      self.section.elements.append(e)
    return []

  def finish_section(self):
    if self.section and self.section.elements:
      # "Demote" subsections
      for e in self.section.elements[1:]:
        if isinstance(e, TitleElement):
          e.level = 2

      self.sections.append(self.section)
    self.section = Section()

  def finish(self):
    self.finish_section()
    return [Article(self.md, self.sections)]


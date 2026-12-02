import re

from directives import is_prose
from elements import (
  MetadataElement, BreakElement, TitleElement, ListElement, ParagraphElement,
  BlockElement, CommentElement,
)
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
    # [label] -> the note: block that answers it
    self.notes = {}
    place_notes(self)

  def __eq__(self, other):
    return isinstance(other, Article) and self.meta == other.meta \
        and self.sections == other.sections

  @property
  def title(self):
    return self.meta.get('article') or self.meta.get('title', 'Untitled Article')


NoteLabel = re.compile(r"^\[([\w-]+)\]$")


def is_note(e):
  return isinstance(e, BlockElement) and e.directive == 'note'


def place_notes(article):
  """
  Decide where each `note:` block goes, so nothing downstream has to.

  A note whose [label] appears as a marker in a paragraph or list item is a
  sidenote: its text is shown at the marker. Any other note is a margin note.
  It hangs on the paragraph above it (comments and other notes in between
  don't count); with no paragraph above, it stands alone and later margin
  notes hang on it.
  """
  markers = set()
  for sec in article.sections:
    for e in sec.elements:
      if is_note(e):
        m = NoteLabel.match((e.args or '').strip())
        e.label = m.group(1) if m else None
        if e.label:
          article.notes[e.label] = e
      spans = e.spans if isinstance(e, ParagraphElement) else []
      if isinstance(e, ListElement):
        spans = [s for item in e.items for s in item]
      markers.update(s.text for s in spans if 'ref' in s.style)

  for sec in article.sections:
    anchor = None
    for e in sec.elements:
      if isinstance(e, ParagraphElement):
        anchor = e
        e.margin_notes = []
      elif isinstance(e, CommentElement):
        pass
      elif is_note(e):
        if e.label in markers:
          e.placement = 'sidenote'
          continue
        e.placement = 'margin'
        e.anchor = anchor
        if anchor:
          anchor.margin_notes.append(e)
        else:
          anchor = e
          e.margin_notes = []
      else:
        anchor = None


class ArticleBuilder:
  """ Groups elements into sections, styles their text, and makes the Article """

  def __init__(self, stylizer=None):
    self.sections = []
    self.section = Section()
    self.md = {}
    self.stylizer = stylizer if stylizer is not None else NoopStyleizer()

  def add(self, e):
    if isinstance(e, MetadataElement):
      self.md = e.attrs
    elif isinstance(e, BreakElement):
      self.finish_section()
    else:
      # Apply styling to the element's spans
      if e.spans and (not isinstance(e, BlockElement) or is_prose(e.directive)):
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

  def finish_section(self):
    if self.section and self.section.elements:
      # "Demote" subsections
      for e in self.section.elements[1:]:
        if isinstance(e, TitleElement):
          e.level = 2

      self.sections.append(self.section)
    self.section = Section()

  def article(self):
    self.finish_section()
    return Article(self.md, self.sections)


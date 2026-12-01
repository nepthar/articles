"""
TreeRenderer: prints the parsed Article the HTML renderer would receive, for
debugging an article. Each element shows its source lines, its type, what it
becomes in HTML, and its text as styled spans.
"""

import json

from elements import (
  BlockElement, CommentElement, ListElement, ParagraphElement, TitleElement,
)
from pipeline import Handler
from render import SimpleHTMLRenderer


def lines_of(e):
  start, end = getattr(e, 'source', (None, None))
  if start is None:
    return 'L?'
  return f"L{start}" if start == end else f"L{start}-{end}"


class TreeRenderer(Handler):
  Indent = '  '
  StyleNames = {'b': 'bold', 'i': 'italic', 'u': 'underline', 'stk': 'strike', 'var': 'code', 'smcaps': 'smallcaps'}

  def __init__(self):
    self.out = []
    self.html = SimpleHTMLRenderer()

  def write(self, depth, text):
    self.out.append(f"{self.Indent * depth}{text}")

  def span(self, s):
    text = json.dumps(s.text, ensure_ascii=False)
    styles = '+'.join(self.StyleNames.get(x, x) for x in s.style)
    if 'l' in s.style:
      return f"link {text} -> {s.link}"
    if 'ref' in s.style:
      found = s.text in self.html.notes
      return f"marker [{s.text}] -> {'sidenote' if found else 'left as literal text: no note: [' + s.text + '] block'}"
    return f"{styles} {text}" if styles else text

  def spans(self, depth, spans):
    for s in spans:
      self.write(depth, self.span(s))

  def element(self, e):
    where = f"{lines_of(e):<9}"
    match e:
      case TitleElement():
        kind = 'major' if e.level == 1 else 'minor'
        tag = self.html.HeadingLevel.get(e.level, 3)
        self.write(2, f'{where}title, {kind} -> <h{tag} id="{self.html.slug(e.text())}">')
        self.spans(7, e.spans)
      case ParagraphElement():
        self.write(2, f"{where}paragraph")
        self.spans(7, e.spans)
      case ListElement():
        kind = {None: 'bullets', '1': 'numbered', 'a': 'lettered a.', 'A': 'lettered A.'}
        self.write(2, f"{where}list, {kind.get(e.order_type, e.order_type)}, {len(e.items)} items")
        for i, item in enumerate(e.items, 1):
          self.write(7, f"item {i}:")
          self.spans(8, item)
      case BlockElement() if e.directive == 'note':
        label = self.html.noteLabel(e)
        if label and label in self.html.refs:
          what = f"text of sidenote [{label}]"
        elif label:
          what = f"margin note: nothing refers to [{label}]"
        else:
          what = "margin note beside the element above"
        self.write(2, f"{where}block note -> {what}")
        self.spans(7, e.spans)
      case BlockElement():
        args = f" {e.args}" if e.args else ''
        becomes = {'code': 'code panel', 'quote': 'blockquote', 'image': 'figure'}.get(e.directive, 'fixed-width <pre>')
        name = 'no directive' if e.directive == 'unknown' else f"{e.directive}:{args}"
        self.write(2, f"{where}block ({name}) -> {becomes}")
        for s in e.spans:
          self.write(7, f"| {s.text}")
      case CommentElement():
        self.write(2, f"{where}comment (not rendered)")
        self.spans(7, e.spans)
      case _:
        self.write(2, f"{where}!! {e.__class__.__name__}: the parser could not read this")
        for s in e.spans:
          self.write(7, f"| {s.text}")

  def handle(self, article):
    self.html.collectNotes(article)
    self.write(0, f"article {json.dumps(article.title, ensure_ascii=False)}")
    if article.meta:
      self.write(1, "metadata")
      for k, v in article.meta.items():
        self.write(2, f"{k}: {v}")
    for n, sec in enumerate(article.sections, 1):
      first, last = sec.elements[0], sec.elements[-1]
      a, b = getattr(first, "source", ("?", "?"))[0], getattr(last, "source", ("?", "?"))[1]
      span = f"L{a}" if a == b else f"L{a}-{b}"
      note = '' if isinstance(first, TitleElement) else ', no heading (preamble)' if n == 1 else ', no heading'
      self.write(0, '')
      self.write(1, f"section {n}  {span}{note}")
      for e in sec.elements:
        self.element(e)
    return []

  def finish(self):
    return self.out

"""
diagnose: a standalone HTML page showing how an article's source was read.

Every source line is listed with its number and its indentation drawn (a dot
per space, an arrow per tab), grouped into coloured bands. In `elements` mode
a band is labelled with the element it became and the HTML that makes; in
`frames` mode with the frame its indentation put it in. Lines fmt would warn
about carry the warning.
"""

import html

import directives
import parse
from elements import (
  BlockElement, CommentElement, ListElement, ParagraphElement, TitleElement,
)
from fmt import Formatter
from framing import (
  TabWidth, BlockFrame, CommentFrame, EmptyFrame, InvalidFrame, ListFrame,
  MetadataFrame, ParagraphFrame, TitleFrame,
)
from render import heading_tag, slug

Modes = ('elements', 'frames')

# Frame class -> (band kind, what the frame is, the indentation that makes one)
Frames = {
  MetadataFrame: ('meta', 'metadata frame', 'key: value lines at the top of the file'),
  TitleFrame: ('title', 'title frame', 'no indent'),
  ParagraphFrame: ('para', 'paragraph frame', '2 spaces'),
  ListFrame: ('list', 'list frame', '3 spaces, then a marker'),
  BlockFrame: ('block', 'block frame', '4 spaces'),
  CommentFrame: ('comment', 'comment frame', '// '),
  EmptyFrame: ('break', 'empty frame', '2 or more blank lines'),
  InvalidFrame: ('invalid', 'invalid frame', 'an indent Articles does not know'),
}

Legend = [
  ('meta', 'metadata'), ('title', 'title'), ('para', 'paragraph'), ('list', 'list'),
  ('block', 'block'), ('comment', 'comment'), ('break', 'section break'),
  ('invalid', 'invalid'),
]

Style = """
:root { color-scheme: light dark; --bg:#fdfdfb; --fg:#222; --dim:#999; --rule:#ddd;
  --meta:#8a6fb0; --title:#c0392b; --para:#2e7d4f; --list:#b7791f; --block:#2b6cb0;
  --comment:#888; --break:#555; --invalid:#e0115f; --warn:#b45309; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#16171a; --fg:#ddd; --dim:#666; --rule:#333; --break:#aaa; --warn:#f0a050; } }
body { background:var(--bg); color:var(--fg); margin:2rem;
  font:14px/1.5 ui-monospace, "Fira Code", Menlo, monospace; }
h1 { font-size:1.2rem; margin:0 0 .3rem; }
p.how { color:var(--dim); margin:.2rem 0 1rem; max-width:70rem; }
.legend span { display:inline-block; margin:0 1rem .5rem 0; padding-left:.5rem;
  border-left:.5rem solid var(--k); }
table { border-collapse:collapse; margin-top:.5rem; }
td { vertical-align:top; padding:0 .8rem; }
td.n { color:var(--dim); text-align:right; user-select:none; padding-right:.6rem; }
td.src { white-space:pre-wrap; word-break:break-word; max-width:60rem;
  border-left:.5rem solid var(--k, transparent);
  background:color-mix(in srgb, var(--k, transparent) 9%, transparent); }
td.what { color:var(--k); max-width:34rem; }
td.what small { color:var(--dim); display:block; }
tr.first td { border-top:1px solid var(--rule); }
tr.section td { padding:1rem .8rem .2rem; font-weight:bold; }
tr.warn td { color:var(--warn); white-space:normal; }
.ws { color:var(--dim); opacity:.7; }
.meta{--k:var(--meta)} .title{--k:var(--title)} .para{--k:var(--para)}
.list{--k:var(--list)} .block{--k:var(--block)} .comment{--k:var(--comment)}
.break{--k:var(--break)} .invalid{--k:var(--invalid)}
"""


def extent(frame):
  return frame.start, frame.start + max(len(frame.lines), 1) - 1


def source_line(raw):
  """One source line as HTML, its leading whitespace drawn."""
  raw = raw.rstrip('\r\n')
  body = raw.lstrip(' \t')
  lead = raw[:len(raw) - len(body)]
  marks, col = [], 0
  for ch in lead:
    if ch == '\t':
      width = TabWidth - col % TabWidth
      marks.append('→' + ' ' * (width - 1))
      col += width
    else:
      marks.append('·')
      col += 1
  return f'<span class="ws">{"".join(marks)}</span>{html.escape(body)}'


def element_label(e):
  """(what the element is, the HTML it becomes)"""
  match e:
    case TitleElement():
      kind = 'major' if e.level == 1 else 'minor'
      return f"title, {kind}", f'<{heading_tag(e.level)} id="{slug(e.text())}">'
    case ParagraphElement():
      return "paragraph", "<p>"
    case ListElement():
      n = len(e.items)
      tag = '<ol>' if e.ordered() else '<ul>'
      return f"list, {e.kind()}, {n} item{'s' * (n != 1)}", tag
    case BlockElement() if e.directive == 'note':
      if e.placement == 'sidenote':
        return f"block, note: [{e.label}]", f"sidenote where [{e.label}] appears"
      return "block, note:", "margin note beside the element above"
    case BlockElement():
      if e.directive == 'unknown':
        return "block, no directive", "<pre>"
      directive = directives.find(e.directive)
      args = f" {e.args}" if e.args else ''
      return f"block, {e.directive}:{args}", directive.becomes if directive else '<pre> (directive not recognised)'
    case CommentElement():
      return "comment", "not rendered"
    case _:
      error = getattr(e, 'exception', None)
      why = f" ({type(error).__name__}: {error})" if error else ''
      return f"{type(e).__name__}", f"an error box: the parser could not read this{why}"


def diagnose(text, mode='elements', name='article'):
  lines = text.splitlines()
  frames = parse.frames(text)
  article = parse.build(frames)

  fmt = Formatter(80)
  fmt.format(text)
  warnings = {}
  for n, msg in fmt.warnings:
    warnings.setdefault(n, []).append(msg)

  # Source line number -> the section that starts there, and the elements a
  # frame became, keyed by the frame's first line.
  sections, elements = {}, {}
  for n, sec in enumerate(article.sections, 1):
    first = sec.elements[0]
    heading = '' if isinstance(first, TitleElement) else ', no heading' + (' (preamble)' if n == 1 else '')
    sections[first.source[0]] = f"section {n}{heading}"
    for e in sec.elements:
      elements.setdefault(e.source[0], []).append(e)

  by_line = {}
  for f in frames:
    start, end = extent(f)
    for n in range(start, end + 1):
      by_line[n] = f

  rows = []
  for n, raw in enumerate(lines, 1):
    f = by_line.get(n)
    kind = Frames[type(f)][0] if f else ''
    start, end = extent(f) if f else (n, n)
    if n == start and mode == 'elements' and n in sections:
      rows.append(f'<tr class="section"><td></td><td colspan="2">{html.escape(sections[n])}</td></tr>')
    first = ' first' if f and n == start else ''
    row = f'<tr class="{kind}{first}"><td class="n">{n}</td><td class="src">{source_line(raw)}</td>'
    if f and n == start:
      row += f'<td class="what" rowspan="{end - start + 1}">{label(f, mode, elements, article)}</td>'
    elif not f:
      row += '<td></td>'
    rows.append(row + '</tr>')
    for msg in warnings.get(n, []):
      rows.append(f'<tr class="warn"><td class="n">!</td><td colspan="2">line {n}: {html.escape(msg)}</td></tr>')

  legend = ''.join(f'<span class="{k}">{v}</span>' for k, v in Legend)
  other = Modes[1 - Modes.index(mode)]
  how = {
    'elements': "Each band is one element: what the parser decided the lines are, "
                "and the HTML they become.",
    'frames': "Each band is one frame: lines grouped by their indentation alone, "
              "before anything reads what they say.",
  }[mode]
  title = f"{html.escape(name)}: {mode}"
  return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{title}</title>
<style>{Style}</style>
</head>
<body>
<h1>{title}</h1>
<p class="how">{how} Dots are spaces and arrows are tabs (a tab is {TabWidth} columns).
Unmarked blank lines only separate elements. For the other view, run with
--diagnose={other}.</p>
<p class="legend">{legend}</p>
<table>
{chr(10).join(rows)}
</table>
</body>
</html>
"""


def label(frame, mode, elements, article):
  kind, what, indent = Frames[type(frame)]
  start, end = extent(frame)
  if mode == 'frames':
    n = end - start + 1
    return f"{what}<small>{html.escape(indent)}; {n} line{'s' * (n != 1)}</small>"
  if isinstance(frame, MetadataFrame):
    keys = ', '.join(article.meta) or 'none'
    return (f"metadata<small>keys: {html.escape(keys)}; the title becomes "
            f"&lt;h1&gt;{html.escape(article.title)}&lt;/h1&gt;</small>")
  if isinstance(frame, EmptyFrame):
    return "section break<small>the next title is a major heading</small>"
  parts = []
  for e in (e for n in range(start, end + 1) for e in elements.get(n, [])):
    name, becomes = element_label(e)
    parts.append(f"{html.escape(name)}<small>&rarr; {html.escape(becomes)}</small>")
  return ''.join(parts) or html.escape(what)

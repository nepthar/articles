"""
directives: what each block directive is, in one place.

A Directive says whether the block's body is prose (reflowed and styled like a
paragraph) or kept line for line, how it renders, and how the tree and the
diagnose page describe it. Adding a directive means adding one entry to Known.

`note:` has no render function: where a note goes depends on the rest of the
article, so the Article places it (see articles.place_notes) and the HTML
renderer writes it there.
"""

import html
import re


class Directive:
  def __init__(self, name, becomes, called, render=None, prose=False):
    self.name = name
    self.becomes = becomes   # the HTML it makes, as the diagnose page says it
    self.called = called     # the same in plain words, for the tree
    self.render = render     # BlockElement -> HTML string
    self.prose = prose


def body(e):
  return [s.text for s in e.spans]


def preformatted(e):
  """A block with no directive, or one Articles doesn't know."""
  return f"<pre>{html.escape(chr(10).join(body(e)))}</pre>"


def code(e):
  lang = f' class="language-{html.escape(e.args)}"' if e.args else ''
  text = html.escape("\n".join(body(e)))
  return f'<pre class="code"><code{lang}>{text}</code></pre>'


def image(e):
  # `image: src`, then lines describing it: the alt text, and a caption Tufte
  # CSS sets in the margin.
  src = html.escape((e.args or '').strip())
  text = html.escape(' '.join(line.strip() for line in body(e) if line.strip()))
  caption = f"<figcaption>{text}</figcaption>" if text else ''
  return f'<figure><img src="{src}" alt="{text}"/>{caption}</figure>'


def quote(e):
  paras, footer = [[]], []
  for line in body(e):
    stripped = line.strip()
    if stripped.startswith(('- ', '~ ')):
      footer.append(html.escape(stripped[2:]))
    elif stripped:
      paras[-1].append(html.escape(stripped))
    elif paras[-1]:
      paras.append([])
  text = ''.join(f"<p>{' '.join(p)}</p>" for p in paras if p)
  foot = f"<footer>{' '.join(footer)}</footer>" if footer else ''
  return f"<blockquote>{text}{foot}</blockquote>"


Columns = re.compile(r" {2,}")
RuleLine = re.compile(r"^[-=]+( {2,}[-=]+)*$")
Number = re.compile(r"^[-+]?[$€£]?\d[\d,.]*%?$")


def table(e):
  # `table: caption`, then one row per line with two or more spaces between
  # cells. The first row is the header. A line of dashes under it is allowed
  # and ignored, as are blank lines. Short rows are padded with empty cells.
  rows = [Columns.split(line.strip()) for line in body(e)
          if line.strip() and not RuleLine.match(line.strip())]
  width = max((len(r) for r in rows), default=0)
  rows = [r + [''] * (width - len(r)) for r in rows]

  def cells(row, tag):
    out = []
    for cell in row:
      num = ' class="num"' if tag == 'td' and Number.match(cell) else ''
      out.append(f"<{tag}{num}>{html.escape(cell)}</{tag}>")
    return f"<tr>{''.join(out)}</tr>"

  caption = (e.args or '').strip()
  if len(caption) > 1 and caption[0] == caption[-1] == '"':
    caption = caption[1:-1]
  parts = ['<div class="table-wrapper"><table>']
  if caption:
    parts.append(f"<caption>{html.escape(caption)}</caption>")
  if rows:
    parts.append(f"<thead>{cells(rows[0], 'th')}</thead>")
  if rows[1:]:
    parts.append(f"<tbody>{''.join(cells(r, 'td') for r in rows[1:])}</tbody>")
  parts.append('</table></div>')
  return ''.join(parts)


Known = {d.name: d for d in [
  Directive('code', '<pre class="code">', 'code panel', code),
  Directive('quote', '<blockquote>', 'blockquote', quote),
  Directive('image', '<figure>', 'figure', image),
  Directive('table', '<table>', 'table', table),
  Directive('note', 'a sidenote or a margin note', 'note', prose=True),
]}


def find(name):
  """The Directive of that name, or None if Articles doesn't know it."""
  return Known.get(name)


def is_prose(name):
  d = find(name)
  return bool(d and d.prose)

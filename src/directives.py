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


Known = {d.name: d for d in [
  Directive('code', '<pre class="code">', 'code panel', code),
  Directive('quote', '<blockquote>', 'blockquote', quote),
  Directive('image', '<figure>', 'figure', image),
  Directive('note', 'a sidenote or a margin note', 'note', prose=True),
]}


def find(name):
  """The Directive of that name, or None if Articles doesn't know it."""
  return Known.get(name)


def is_prose(name):
  d = find(name)
  return bool(d and d.prose)

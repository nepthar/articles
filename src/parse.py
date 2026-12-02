"""
parse: source text in, frames or an Article out.

  frames(text)   the frames indentation alone makes of the source
  build(frames)  the Article those frames become
  parse(text)    both steps: the Article for this source text

Everything that needs a parsed article (the CLI, the tree, the diagnose page,
fmt, the tests) comes through here, so they all read an article the same way.
`styled=False` leaves inline styles such as *italic* as plain text.
"""

from articles import ArticleBuilder
from decoders import FrameDecoder
from framing import LineFramer
from pipeline import Pipeline, RightStripCharacters
from text import InlineMarkdownStyleizer, NoopStyleizer


def frames(text):
  return Pipeline([RightStripCharacters, LineFramer()]).process(text.splitlines())


def build(frames, styled=True):
  stylizer = InlineMarkdownStyleizer() if styled else NoopStyleizer()
  return Pipeline([FrameDecoder(), ArticleBuilder(stylizer=stylizer)]).process(frames)[0]


def parse(text, styled=True):
  return build(frames(text), styled)

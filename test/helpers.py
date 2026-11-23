import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from framing import LineFramer
from pipeline import Pipeline, RightStripCharacters
from decoders import FrameDecoder
from articles import Article, Section, ArticleBuilder
from elements import ParagraphElement, TitleElement, BlockElement, ListElement, CommentElement
from text import Span, NoopStyleizer, InlineMarkdownStyleizer
from render import SimpleHTMLRenderer


def parse(text):
    """Parse a string of article text and return an Article."""
    pipeline = Pipeline([
        RightStripCharacters,
        LineFramer(),
        FrameDecoder(),
        ArticleBuilder(stylizer=NoopStyleizer()),
    ])
    results = pipeline.process(text.splitlines())
    return results[0]


def render(text):
    """Render a string of article text to the HTML that --fragment writes."""
    pipeline = Pipeline([
        RightStripCharacters,
        LineFramer(),
        FrameDecoder(),
        ArticleBuilder(stylizer=InlineMarkdownStyleizer()),
        SimpleHTMLRenderer(fragment=True),
    ])
    return ''.join(f"{line}\n" for line in pipeline.process(text.splitlines()))


def span(text): return Span(text)
def p(*texts): return ParagraphElement([Span(t) for t in texts])
def h(text, level=1): return TitleElement([Span(text)], level=level)
def section(*elements): s = Section(); s.elements = list(elements); return s
def article(sections, meta={}): return Article(meta, [], list(sections))

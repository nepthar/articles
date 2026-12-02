import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

import parse as parsing
from articles import Article, Section
from elements import ParagraphElement, TitleElement, BlockElement, ListElement, CommentElement
from text import Span
from render import SimpleHTMLRenderer
from tree import TreeRenderer


def parse(text):
    """Parse a string of article text and return an Article, inline styles left as text."""
    return parsing.parse(text, styled=False)


def render(text):
    """Render a string of article text to the HTML that --fragment writes."""
    lines = SimpleHTMLRenderer(fragment=True).render(parsing.parse(text))
    return ''.join(f"{line}\n" for line in lines)


def tree(text):
    """The text that --tree prints for a string of article text."""
    return ''.join(f"{line}\n" for line in TreeRenderer().render(parsing.parse(text)))


def span(text): return Span(text)
def p(*texts): return ParagraphElement([Span(t) for t in texts])
def h(text, level=1): return TitleElement([Span(text)], level=level)
def section(*elements): s = Section(); s.elements = list(elements); return s
def article(sections, meta={}): return Article(meta, list(sections))

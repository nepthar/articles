from helpers import article, section, h
from elements import BlockElement
from text import Span


def expected():
    return article([section(
        h("Stacked Blocks Test"),
        BlockElement('quote', None, [Span("First quote.")]),
        BlockElement('quote', None, [Span("Second quote.")]),
        BlockElement('code', 'python', [Span("a = 1"), Span(""), Span("b = 2")]),
    )])

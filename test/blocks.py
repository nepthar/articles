from helpers import article, section, h, p
from elements import BlockElement
from text import Span


def expected():
    return article([section(
        h("Blocks Test"),
        p("Before blocks."),
        BlockElement('unknown', (), [Span("A block with no directive."), Span("It has two lines.")]),
        p("Between."),
        BlockElement('code', 'python', [Span('print("hello")')])
    )])

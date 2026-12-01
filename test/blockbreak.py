from helpers import article, section, h, p
from elements import BlockElement
from text import Span


def expected():
    return article([
        section(h("First"), BlockElement('quote', None, [Span("A quote.")])),
        section(h("Second Major"), p("Text.")),
    ])

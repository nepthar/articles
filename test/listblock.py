from helpers import article, section, h
from elements import BlockElement, ListElement
from text import Span


def expected():
    return article([section(
        h("List Block Test"),
        ListElement([[Span("one")], [Span("two")]], order_type=None),
        BlockElement('code', 'python', [Span('print(1)')]),
        ListElement([[Span("three continued")]], order_type=None),
    )])

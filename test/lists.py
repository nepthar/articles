from helpers import article, section, h, p
from elements import ListElement
from text import Span


def expected():
    return article([section(
        h("Lists Test"),
        ListElement([[Span("eggs")], [Span("milk")], [Span("goats")]], order_type=None),
        p("Interlude."),
        ListElement([[Span("first")], [Span("second")], [Span("third")]], order_type="1")
    )])

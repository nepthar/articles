from helpers import article, section, h, p
from elements import CommentElement
from text import Span


def expected():
    return article([section(
        h("Comments Test"),
        p("Paragraph before."),
        CommentElement([Span("A comment line.")]),
        p("Paragraph after.")
    )])

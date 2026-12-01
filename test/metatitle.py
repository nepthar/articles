from helpers import article, section, h, p
from elements import CommentElement
from text import Span


def expected():
    return article([section(
        h("Heading"),
        p("Para."),
        CommentElement([Span("a comment")]),
    )], meta={'title': 'T'})

from helpers import article, section, h, p


def expected():
    return article([section(
        h("Paragraphs"),
        p("Line one of paragraph one. Line two of paragraph one."),
        p("Paragraph two.")
    )])

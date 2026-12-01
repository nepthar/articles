from helpers import article, section, h, p


def expected():
    return article([section(
        h("Heading Right Above"),
        p("A paragraph with no blank line before it."),
    )])

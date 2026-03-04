from helpers import article, section, h, p


def expected():
    return article([
        section(
            h("Section One"),
            p("Intro paragraph."),
            h("Minor Title", level=2),
            p("Minor paragraph.")
        ),
        section(
            h("Section Two"),
            p("Final paragraph.")
        )
    ])

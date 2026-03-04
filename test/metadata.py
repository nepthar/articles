from helpers import article, section, p


def expected():
    return article(
        [section(p("Main content."))],
        meta={'article': 'Test Article', 'author': 'Test Author'}
    )

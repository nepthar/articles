from helpers import *

# Two blank lines after a list are a section break, like after any element.
def expected():
  return article([
    section(ListElement([[span("one")], [span("two")]], None)),
    section(h("Next Major"), p("After.")),
  ], meta={'title': 'List Break'})

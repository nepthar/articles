import html

from elements import TitleElement, ParagraphElement, ListElement, BlockElement, UnknownElement, CommentElement, Element
from text import Span
from pipeline import Handler
import sys


DefaultStyle = """
body {
      font-family: sans-serif;
      color: #333;
      margin: 2em auto;
      max-width: 800px;
      padding: 0 1em;
      line-height: 1.7;
    }

    h1 {
      font-size: 2.2em;
      margin-bottom: 0.5em;
      color: #222;
    }

    h2 {
      font-size: 1.5em;
      margin-bottom: 0.3em;
      color: #333;
    }

    p {
      margin-bottom: 1em;
      text-indent: 2em;
      max-width: 38em;
    }

    .section {
      margin-bottom: 2em;
      padding-bottom: 1em;
      border-bottom: 1px solid #ddd;
    }

    .section:last-child {
      border-bottom: none;
    }

    .major-title {
      font-size: 2.5em;
      margin-bottom: 0.75em;
      color: #111;
      margin-top: 1.5em;
      text-indent: 0;
    }

    .minor-title {
      font-size: 1.8em;
      margin-bottom: 0.5em;
      color: #222;
      text-indent: 0;
    }

    .unknown-block {
      background-color: #f0f0f0;
      border: 1px solid #ccc;
      padding: 1em;
      margin: 1em 0;
      border-radius: 5px;
      font-family: monospace;
      color: #8b0000;
      max-width: 38em;
      white-space: pre-wrap;
    }

    .comment {
      color: gray;
      font-style: italic;
      margin-bottom: 1em;
      text-indent: 2em;
      max-width: 38em;
    }

    pre {
      background-color: #f8f8f8;
      border: 1px solid #ddd;
      padding: 1em;
      margin: 1em 0;
      overflow-x: auto;
      border-radius: 5px;
      line-height: 1.4;
      max-width: 38em;
    }

    ul,
    ol {
      margin-left: 3em;
      margin-bottom: 1em;
      max-width: 38em;
    }

    li {
      margin-bottom: 0.5em;
    }

    ol li {
      list-style-type: decimal;
    }

    ul li {
      list-style-type: disc;
    }

    .compact-list li {
      margin-bottom: 0;
    }"""


class Renderer(Handler):
  pass


class PythonRenderer(Renderer):

  HeaderTemplate = """
  # This should be python code
  """

  def __init__(self):
    self.parts = []
    self.sections = 0

class SimpleHTMLRenderer(Renderer):
    HeaderTemplate = """
  <!DOCTYPE html>
  <html lang="en">
  <head>
    <meta charset="utf-8"/>
    <title>{title}</title>
    <meta name="viewport" content="width=device-width, initial-scale=1"/>
    <link rel="stylesheet" href="tufte.css"/>
  </head>"""
    Heading = '<h{lvl} id="{id}">{text}</h{lvl}>'
    BeginSection = "<section>"
    EndSection = "</section>"
    Paragraph = "<p>{}</p>"
    Quote = "<blockquote><p>{}</p></blockquote>"
    Code = "<code>{}</code>"
    Pre = "<pre>{}</pre>"
    BlockElement = "<h3>Block Element: {kind}</h3><pre>{text}</pre>"
    Unknown = "<h3>Unknown Element: {kind}</h3><pre>{text}</pre>"
    FooterTemplate = "</html>"

    def __init__(self):
        self.parts = []
        self.sections = 0
        self.written = []

    def write(self, part):
        self.written.append(part)

    def spanText(self, spans):
        parts = []
        for s in spans:
            for style in s.style:
                parts.append(f"<{style}>")

            parts.append(html.escape(s.text))

            for style in s.style:
                parts.append(f"</{style}>")

        return "\n".join(parts)

    def renderBody(self, e: Element):
        text = self.spanText(e.spans)

        match e:
            case TitleElement():
                self.write(self.Heading.format(lvl=e.level, id=e.pid, text=text))

            case ParagraphElement():
                self.write(self.Paragraph.format(text))

            case ListElement():
                if e.ordered():
                    self.write("<ol>")
                else:
                    self.write("<ul>")
                for item_spans in e.items:
                    item_text = html.escape(self.spanText(item_spans))
                    self.write(f"<li>{item_text}</li>")
                if e.ordered():
                    self.write("</ol>")
                else:
                    self.write("</ul>")

            case CommentElement():
                pass

            case BlockElement():
                self.write(self.BlockElement.format(kind=e.directive, text=text))

            case UnknownElement():
                self.write(self.Unknown.format(kind="Undecodeable", text=text))

            case Element():
                kind = e.__class__.__name__
                self.write(self.Unknown.format(kind=kind, text=text))

            case other:
                raise Exception(f"Got something that wasn't an element: {other}")

    def handle(self, article):
        print(article.title)
        headerString = self.HeaderTemplate.format(title=article.title)
        self.write(headerString)

        self.write("<body><article>")
        self.write(f"<h1>{article.title}</h1>")

        for sec in article.sections:
            self.write("<section>")
            for element in sec.elements:
                self.renderBody(element)
            self.write("</section>")

        self.write("</article></body></html>")

    def finish(self):
        return self.written

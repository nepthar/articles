import html
import re

import directives
from elements import TitleElement, ParagraphElement, ListElement, BlockElement, CommentElement, Element


# Tufte CSS uses h1 for the article title, h2 and h3 for sections.
HeadingLevel = {1: 2, 2: 3}


def heading_tag(level):
    """The HTML tag a title of this level renders as."""
    return f"h{HeadingLevel.get(level, 3)}"


def slug(text):
    """The id a title gets."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class SimpleHTMLRenderer:
    """Walks an Article and returns its HTML, a line at a time."""

    HeaderTemplate = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>{title}</title>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <link rel="stylesheet" href="tufte.css"/>
</head>
<body>"""
    FooterTemplate = "</body>\n</html>"

    # Span style -> HTML tag. Links ('l') are handled separately.
    Tags = {
        'b': 'b', 'i': 'i', 'u': 'u', 'stk': 's', 'sub': 'sub', 'sup': 'sup',
        'var': 'code',
    }

    def __init__(self, fragment=False):
        self.fragment = fragment
        self.written = []
        self.notes = {}
        self.margin_count = 0

    def write(self, part):
        self.written.append(part)

    def sidenote(self, label):
        key = f"sn-{label}"
        text = self.spanText(self.notes[label].spans)
        return (f'<label for="{key}" class="margin-toggle sidenote-number"></label>'
                f'<input type="checkbox" id="{key}" class="margin-toggle"/>'
                f'<span class="sidenote">{text}</span>')

    def marginnote(self, e):
        self.margin_count += 1
        key = f"mn-{self.margin_count}"
        return (f'<label for="{key}" class="margin-toggle">&#8853;</label>'
                f'<input type="checkbox" id="{key}" class="margin-toggle"/>'
                f'<span class="marginnote">{self.spanText(e.spans)}</span>')

    def marginnotes(self, e):
        """The margin notes that hang on this element."""
        return ''.join(self.marginnote(n) for n in e.margin_notes)

    def spanText(self, spans):
        parts = []
        for s in spans:
            text = html.escape(s.text)
            for style in s.style:
                if style == 'ref':
                    if s.text in self.notes:
                        text = self.sidenote(s.text)
                    else:
                        text = f"[{text}]"
                elif style == 'l':
                    text = f'<a href="{html.escape(s.link or "")}">{text}</a>'
                elif style == 'smcaps':
                    text = f'<span class="smallcaps">{text}</span>'
                elif style in self.Tags:
                    tag = self.Tags[style]
                    text = f"<{tag}>{text}</{tag}>"
            parts.append(text)
        return "".join(parts)

    def renderBlock(self, e):
        if e.directive == 'note':
            # A sidenote is written at its marker and a margin note with the
            # paragraph it hangs on; only one standing alone is written here.
            if e.placement == 'margin' and e.anchor is None:
                self.write(f"<p>{self.marginnote(e)}{self.marginnotes(e)}</p>")
            return
        directive = directives.find(e.directive)
        self.write(directive.render(e) if directive else directives.preformatted(e))

    def renderBody(self, e: Element):
        match e:
            case TitleElement():
                text = self.spanText(e.spans)
                tag = heading_tag(e.level)
                self.write(f'<{tag} id="{slug(e.text())}">{text}</{tag}>')

            case ParagraphElement():
                self.write(f"<p>{self.spanText(e.spans)}{self.marginnotes(e)}</p>")

            case ListElement():
                tag = "ol" if e.ordered() else "ul"
                kind = f' type="{e.order_type}"' if e.order_type in ('a', 'A', 'i', 'I') else ''
                start = f' start="{e.start}"' if e.ordered() and e.start != 1 else ''
                self.write(f"<{tag}{kind}{start}>")
                for item_spans in e.items:
                    self.write(f"<li>{self.spanText(item_spans)}</li>")
                self.write(f"</{tag}>")

            case CommentElement():
                pass

            case BlockElement():
                self.renderBlock(e)

            case other:
                kind = other.__class__.__name__
                text = html.escape("\n".join(s.text for s in other.spans))
                self.write(f'<pre class="unknown">{kind}\n{text}</pre>')

    def render(self, article):
        """The article's HTML as a list of lines."""
        self.written = []
        self.notes = article.notes
        self.margin_count = 0
        title = html.escape(article.title)
        if not self.fragment:
            self.write(self.HeaderTemplate.format(title=title))

        self.write("<article>")
        self.write(f"<h1>{title}</h1>")
        subtitle = article.meta.get('subtitle')
        if subtitle:
            self.write(f'<p class="subtitle">{html.escape(subtitle)}</p>')

        for sec in article.sections:
            self.write("<section>")
            for element in sec.elements:
                self.renderBody(element)
            self.write("</section>")

        self.write("</article>")
        if not self.fragment:
            self.write(self.FooterTemplate)
        return self.written

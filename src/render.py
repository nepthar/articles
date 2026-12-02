import html
import re

from elements import TitleElement, ParagraphElement, ListElement, BlockElement, CommentElement, Element
from pipeline import Handler


class SimpleHTMLRenderer(Handler):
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

    # Tufte CSS uses h1 for the article title, h2 and h3 for sections.
    HeadingLevel = {1: 2, 2: 3}

    NoteLabel = re.compile(r"^\[([\w-]+)\]$")

    def __init__(self, fragment=False):
        self.fragment = fragment
        self.written = []
        self.notes = {}
        self.refs = set()
        self.margin_count = 0

    def write(self, part):
        self.written.append(part)

    def noteLabel(self, e):
        m = self.NoteLabel.match((e.args or '').strip())
        return m.group(1) if m else None

    def collectNotes(self, article):
        for sec in article.sections:
            for e in sec.elements:
                if isinstance(e, BlockElement) and e.directive == 'note':
                    label = self.noteLabel(e)
                    if label:
                        self.notes[label] = e
                spans = e.spans if isinstance(e, ParagraphElement) else []
                if isinstance(e, ListElement):
                    spans = [s for item in e.items for s in item]
                self.refs.update(s.text for s in spans if 'ref' in s.style)

    def sidenote(self, label):
        key = f"sn-{label}"
        text = self.spanText(self.notes[label].spans)
        return (f'<label for="{key}" class="margin-toggle sidenote-number"></label>'
                f'<input type="checkbox" id="{key}" class="margin-toggle"/>'
                f'<span class="sidenote">{text}</span>')

    def marginnote(self, e):
        self.margin_count += 1
        key = f"mn-{self.margin_count}"
        note = (f'<label for="{key}" class="margin-toggle">&#8853;</label>'
                f'<input type="checkbox" id="{key}" class="margin-toggle"/>'
                f'<span class="marginnote">{self.spanText(e.spans)}</span>')
        last = self.written[-1] if self.written else ''
        if last.startswith('<p>') and last.endswith('</p>'):
            self.written[-1] = last[:-4] + note + '</p>'
        else:
            self.write(f'<p>{note}</p>')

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

    @staticmethod
    def slug(text):
        return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")

    def renderBlock(self, e):
        lines = [s.text for s in e.spans]
        match e.directive:
            case 'note':
                if self.noteLabel(e) not in self.refs:
                    self.marginnote(e)
            case 'code':
                lang = f' class="language-{html.escape(e.args)}"' if e.args else ''
                code = html.escape("\n".join(lines))
                self.write(f'<pre class="code"><code{lang}>{code}</code></pre>')
            case 'image':
                # `image: src`, then lines describing it: the alt text, and a
                # caption Tufte CSS sets in the margin.
                src = html.escape((e.args or '').strip())
                text = html.escape(' '.join(line.strip() for line in lines if line.strip()))
                caption = f"<figcaption>{text}</figcaption>" if text else ''
                self.write(f'<figure><img src="{src}" alt="{text}"/>{caption}</figure>')
            case 'quote':
                paras, footer = [[]], []
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith(('- ', '~ ')):
                        footer.append(html.escape(stripped[2:]))
                    elif stripped:
                        paras[-1].append(html.escape(stripped))
                    elif paras[-1]:
                        paras.append([])
                body = ''.join(f"<p>{' '.join(p)}</p>" for p in paras if p)
                foot = f"<footer>{' '.join(footer)}</footer>" if footer else ''
                self.write(f"<blockquote>{body}{foot}</blockquote>")
            case _:
                self.write(f"<pre>{html.escape(chr(10).join(lines))}</pre>")

    def renderBody(self, e: Element):
        match e:
            case TitleElement():
                text = self.spanText(e.spans)
                lvl = self.HeadingLevel.get(e.level, 3)
                ident = self.slug(e.text())
                self.write(f'<h{lvl} id="{ident}">{text}</h{lvl}>')

            case ParagraphElement():
                self.write(f"<p>{self.spanText(e.spans)}</p>")

            case ListElement():
                tag = "ol" if e.ordered() else "ul"
                kind = e.order_type if e.order_type in ('a', 'A') else None
                self.write(f'<ol type="{kind}">' if kind else f"<{tag}>")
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

    def handle(self, article):
        title = html.escape(article.title)
        self.collectNotes(article)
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
        return []

    def finish(self):
        return self.written

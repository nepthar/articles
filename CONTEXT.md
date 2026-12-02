# Articles

A plain-text document format that reads cleanly as raw text, and the parser
that turns it into HTML. Structure comes from indentation and blank lines.

## Language

### The document

**Article**:
One document in the Articles format: metadata, then sections.
_Avoid_: post (that is the blog's word), document, page

**Metadata**:
The `key: value` lines at the very top of an article, ending at the first line that isn't one. `title` names the article.
_Avoid_: front matter, header

**Section**:
A run of elements between section breaks. Its first title, if it has one, is its major heading.

**Section break**:
Two or more blank lines in a row. One blank line only separates elements.

**Preamble**:
A first section that has no heading. Its text is indented like any other; unindented text is always a title.
_Avoid_: intro, lede

### Reading the source

**Frame**:
A run of consecutive source lines grouped by indentation alone, before anything reads what they say: title (no indent), paragraph (2), list (3), block (4), comment, metadata, empty, invalid.
_Avoid_: chunk, group

**Element**:
What a frame is decoded into, and what gets rendered: title, paragraph, list, block, comment. One frame can become several elements.
_Avoid_: block (a block is one kind of element), node

**Title**:
An unindented line. The first title in a section is **major**; later ones in the same section are **minor**.
_Avoid_: heading for the source line; a heading is what a title renders as

**Block**:
The element made from lines indented 4 spaces. Its first line may be a directive.
_Avoid_: using "block" for elements in general

**Directive**:
A `name: args` first line of a block that says how to render it: `code:`, `quote:`, `note:`, `image:`, `table:`.

**Marker**:
A `[label]` in a paragraph or list item that a `note: [label]` block answers. A `[label]` nothing answers is left as written.
_Avoid_: reference, footnote number (also not a list marker, the `-` or `1.` that starts a list item)

**Sidenote**:
A note whose label appears as a marker. Its text is shown at the marker.

**Margin note**:
Any other note. It hangs on the paragraph above it, or stands alone if there is none.
_Avoid_: aside, footnote

**Span**:
A piece of an element's text with one set of inline styles.

### Tools

**Fragment**:
The rendered `<article>` alone, without a page around it.

**Tree**:
The parsed article printed as indented text for a terminal.

**Diagnose page**:
A standalone HTML page listing every source line with its indentation drawn, banded by element or by frame.
_Avoid_: debug view

**Canonical form**:
An article as `fmt` writes it: wrapped paragraphs, spaces for tabs, one blank line between elements, two before a major title. Formatting never changes an article's content.

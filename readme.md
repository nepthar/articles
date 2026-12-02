# Articles

A plain-text document format and Python parser that converts `.article` files to HTML.
Inspired by RFCs — uses indentation to signal structure instead of Markdown's symbol noise.
The goal is a format that reads cleanly as raw text and publishes cleanly as HTML.

Run it:

```
python3 ./src -o output.html samples/lists.article
```

`--fragment` writes only the `<article>`, for embedding in a page of your own.
`--meta` prints the article's metadata as JSON instead of HTML.

With no file, or `-`, the article is read from stdin and the result goes to
stdout, so another program can use Articles as a filter:

```
python3 ./src --fragment < post.article
python3 ./src --meta < post.article
```

## Checking an article

`python3 src --diagnose FILE` writes `FILE.diagnose.html` (or `-o`) and prints
its path. The page lists every source line with its number and its
indentation drawn, a dot per space and an arrow per tab, in coloured bands.
Each band is one element, labelled with what the parser took it for (title
major or minor, paragraph, list, block and its directive, comment, metadata,
section break) and the HTML it becomes. Lines `fmt` would warn about carry
the warning. `--diagnose=frames` bands the lines by frame instead: how
indentation alone grouped them, before anything read what they say. Start
with elements; look at frames when an element is not what the indentation
should have made.

`python3 src --tree FILE` prints what the parser made of a file instead of
HTML: each section, and each element with its source lines, its type, what it
becomes in HTML, and its text split into styled spans. When a page looks
wrong, this shows whether the parser or the stylesheet is to blame.

`python3 src/fmt.py FILE` prints the file in canonical form: paragraphs and
list items wrapped at 80 columns (`--width N` to change it; RFCs use 72),
one blank line between elements, two before a major heading. Titles,
metadata, comments and blocks are kept as written. `--write` rewrites files
in place and `--check` exits 1 if any need it. It also warns, with line
numbers, about lines that will be read differently than they look, such as a
4-space line inside a paragraph. Before writing, it parses its output again
and refuses if the article's content would change.

To see everything at once, `python3 process_samples.py` renders `samples/`
and `test/render_cases/` into `output/` with an index page and opens it. `--theme DIR` applies a folder of stylesheets on top of tufte.css,
e.g. `--theme ~/Code/blorm/theme` to preview the blog's look.

`workspace.sh` has convenience commands; `articles.test` runs the tests.


## The Format

Structure is entirely indentation-driven:

```
title: My Title            <- metadata (key: value, at top of file only)
author: J. Parker

  Text before the first title is the preamble. It is indented
  like any other paragraph.


First Major Section        <- title: 0 spaces, unindented

  This is a paragraph.    <- paragraph: 2 spaces, text is reflowed
  Same paragraph.

  This is a new paragraph.

Minor Section Title        <- minor title: also 0 spaces, but follows a
                              single blank line (not a double blank line)

   - list item one         <- list: 3 spaces + marker
   - list item two

    code: python           <- block: 4 spaces + optional directive on first line
    def hello():
        print("hi")

  // This is a comment.    <- comment: stripped from output
```

**Unindented text is always a title**, including before the first heading.
A first section with no title is the preamble.

**Tabs** count as 2 columns, so one tab is a paragraph indent and two are a
block indent. `fmt` rewrites them as spaces.

**Section breaks:** A single blank line is a minor break (same section, new paragraph).
Two consecutive blank lines start a new major section. The first title after a double
blank line is rendered as a major heading (`h2`); subsequent titles in the same section
are minor headings (`h3`).

See `samples/` and `test/render_cases/` for working examples.


## Lists

A list is lines indented 3 spaces that start with a marker and a space:
`-`, `*` or `o` for bullets; `1.` or `+` for numbers; `a.` or `A.` for
letters; `i.` or `I.` for roman numerals. A line without a marker continues
the item above, however it is indented; a blank line between items is fine.

A different kind of marker starts a new list. Numbers are kept as written: a
list that begins `3.` starts at three, and a jump (`1. 2.` then `5.`) starts
a new list at five. Repeating a number (`1. 1. 1.`) is one list.

`i.` is roman at the start of a list and the letter i after `h.`. Lists do
not nest: a deeper `- ` is text of the item above it. A line with a marker
right under a paragraph, with no blank line between, is paragraph text; `fmt`
warns about it.


## Block Directives

Blocks (4-space indent) can declare a directive on their first line: `directive: args`.
The directive controls how the block is rendered. Currently recognized:

- `code: language` — code block
- `quote:` — blockquote; a line starting with `- ` is the attribution
- `note: [label]` — the text of a sidenote, placed where `[label]` appears in
  a paragraph or list item. Without a label (or with a label nothing refers
  to), it becomes an unnumbered margin note beside the paragraph above it.
- `image: src` — a figure. The lines under it describe the image: they are
  its alt text and its caption, which Tufte CSS sets in the margin.
- `table: caption` — a table. Each line is a row, with two or more spaces
  between cells; the first row is the header. A line of dashes under the
  header is allowed and ignored. Cells that are numbers get `class="num"`.
- `tex:` — LaTeX (future)

Unrecognized directives fall back to a preformatted block.

A block may contain blank lines. After a blank line, a directive line starts a
new block, so blocks can be stacked:

```
    quote:
    One quote.
      - Someone

    quote:
    Another.
      - Someone else
```

A `[label]` with no matching `note:` block is left as written, so `[sic]` is
safe.


## Source Layout

```
src/
  __main__.py     Entry point. CLI args handled here.
  parse.py        Source text in, frames or an Article out. Everything that needs
                  a parsed article comes through here.
  framing.py      frame: classifies raw lines into typed Frames by indentation.
  decoders.py     decode: converts a Frame into Elements. One Decoder per Frame
                  type. list_items is the one reading of a list frame.
  directives.py   What each block directive is: prose or not, how it renders, how
                  the tree and the diagnose page describe it.
  elements.py     Element types (TitleElement, ParagraphElement, BlockElement, etc.)
  articles.py     ArticleBuilder: groups Elements into Sections and an Article, and
                  decides where each note goes (place_notes).
  render.py       SimpleHTMLRenderer: walks an Article and returns HTML.
  text.py         Span, Stylizer, collect_prose/collect_poetry, InlineMarkdownStyleizer.
  diagnose.py     The --diagnose HTML page: source lines banded by element or frame.
  tree.py         The --tree text view of the parsed article.
  fmt.py          The formatter, and its warnings about misread lines.
  misc.py         KeyValue parser, for metadata lines.

samples/          Working .article files for manual testing.
test/             `python3 test/run.py`. name.article + name.py compare the parsed
                  Article; render_cases/name.article + name.html compare the
                  --fragment HTML, and + name.tree the --tree text; fmt_cases/name.article + name.expected (and
                  name.warnings) check fmt.py at width 40. Read a new snapshot
                  before saving it.
meta/             Editor support (Sublime Text syntax). See meta/readme.md.
todo.md           What's left to do.
```


## How an Article Is Read

```
source text
  → framing.frame        lines grouped into typed Frames, by indentation alone
  → decoders.decode      each Frame becomes one or more Elements
  → ArticleBuilder       Elements grouped into Sections, their text styled,
                         the notes placed: an Article
```

`parse.py` is the only place these are put together: `parse.frames(text)`
runs the first step and `parse.parse(text)` all three. What reads the Article
is a plain call: `SimpleHTMLRenderer.render`, `TreeRenderer.render`,
`diagnose`.

A decoder that raises doesn't end the run. Its frame becomes an
InvalidElement that carries the error; it renders as an error box, and the
tree and the diagnose page say what went wrong.

To add a block directive, add an entry to `Known` in `directives.py`.


## Current Status

Parsing and HTML rendering work for titles, paragraphs, lists, comments,
inline styles and links, and the `code`, `quote`, `note`, `image` and `table`
blocks. Output
follows Tufte CSS conventions: `h1` for the article title, `h2`/`h3` for
major/minor headings, `<section>` per major section, a `subtitle` metadata
line as `p.subtitle`. A full page (without `--fragment`) links to `tufte.css`,
which must sit next to the output file; a copy is in this folder. See
`todo.md` for what's left.

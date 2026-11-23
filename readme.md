# Articles

A plain-text document format and Python parser that converts `.article` files to HTML.
Inspired by RFCs — uses indentation to signal structure instead of Markdown's symbol noise.
The goal is a format that reads cleanly as raw text and publishes cleanly as HTML.

Run it:

```
python3 ./src -o output.html samples/basic.article
```

`--fragment` writes only the `<article>`, for embedding in a page of your own.

The `workspace.sh` file has a `articles.test-basic` convenience command.


## The Format

Structure is entirely indentation-driven:

```
article: My Title          <- metadata (key: value, at top of file only)
author: J. Parker

Preamble text goes here before the first heading. It's not indented.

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

**Section breaks:** A single blank line is a minor break (same section, new paragraph).
Two consecutive blank lines start a new major section. The first title after a double
blank line is rendered as a major heading (`h1`); subsequent titles in the same section
are minor headings (`h2`).

See `samples/basic.article` for a full working example, and `spec/spec.txt` for the
original spec document (itself written in Articles format).


## Block Directives

Blocks (4-space indent) can declare a directive on their first line: `directive: args`.
The directive controls how the block is rendered. Currently recognized:

- `code: language` — code block
- `quote:` — blockquote; a line starting with `- ` is the attribution
- `note: [label]` — the text of a sidenote, placed where `[label]` appears in
  a paragraph or list item. Without a label (or with a label nothing refers
  to), it becomes an unnumbered margin note beside the paragraph above it.
- `table:` — tabular data (future)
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
  __main__.py     Entry point. Builds and runs the pipeline. CLI args handled here.
  pipeline.py     Handler/Pipeline abstractions. Core of the architecture.
  framing.py      LineFramer: classifies raw lines into typed Frames by indentation.
  decoders.py     FrameDecoder: converts Frames into Elements. One Decoder per Frame type.
  elements.py     Element types (TitleElement, ParagraphElement, BlockElement, etc.)
  articles.py     ArticleBuilder: groups Elements into Sections and Articles.
  render.py       SimpleHTMLRenderer: walks an Article and emits HTML.
  text.py         Span, Stylizer, collect_prose/collect_poetry, InlineMarkdownStyleizer.
  misc.py         KeyValue parser, utilities.
  debug.py        Debug handlers (SpyHandler wrappers, dumpers). Some are stale.
  blocks/         Planned extension point for custom block decoders. Currently empty.

samples/          Working .article files for manual testing.
spec/             Original spec (spec.txt, written in Articles format — mostly complete).
brainstorm/       Scratch files. Not part of the spec or test suite.
test/             `python3 test/run.py`. name.article + name.py compare the parsed
                  Article; render_cases/name.article + name.html compare the
                  --fragment HTML. Read a new snapshot before saving it.
todo.md           Prioritized bug and improvement list.
```


## Pipeline Architecture

Processing is a linear pipeline of `Handler` objects. Each handler receives items,
does work, and returns a list of output items (which may be empty, one, or many).

```
text lines
  → RightStripCharacters         strips trailing whitespace
  → LineFramer                   groups lines into typed Frames
  → FrameDecoder                 converts each Frame to one or more Elements
  → ArticleBuilder               accumulates Elements into Sections into an Article
  → IdentifyElements             assigns pids to items (currently misplaced, see todo)
  → SimpleHTMLRenderer           walks the Article and emits HTML strings
  → FileWriter / StdoutPrinter   writes output
```

`Handler` is the base class (`pipeline.py`). Key methods: `handle(item) -> list`,
`finish() -> list`. `SimpleHandler` wraps a plain function. `SpyHandler` wraps any
handler to log its inputs/outputs for debugging.

The pipeline is assembled in `__main__.py:create_pipeline()`.


## Current Status

Parsing and HTML rendering work for titles, paragraphs, lists, comments,
inline styles and links, and the `code`, `quote` and `note` blocks. Output
follows Tufte CSS conventions: `h1` for the article title, `h2`/`h3` for
major/minor headings, `<section>` per major section, a `subtitle` metadata
line as `p.subtitle`. See `todo.md` for what's left.

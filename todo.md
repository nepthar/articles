Todo
====

Bugs to fix and improvements, roughly in priority order.


Bugs (broken right now)
-----------------------

[x] Fix closing tag bug in render.py
    render.py:169 has `f"</{s}>"` where `s` is a style string like 'b',
    but `s` is actually being formatted as the Span object repr. Should be
    `f"</{style}>"`. One character fix. This is why the output contains
    `</Span(bold)>` garbage in the rendered HTML.

[ ] Fix element IDs always rendering as "None"
    IdentifyElements runs after ArticleBuilder and receives Article objects,
    not individual elements. Article has self.tag = None, so it gets
    pid = "None-0". The TitleElements inside sections never get a pid
    assigned. Either move IdentifyElements before ArticleBuilder, or move ID
    generation into the renderer as it walks section elements.

[ ] Fix CommentElement rendering as "Unknown Element"
    CommentElement has no case in renderBody(). It falls through to the
    catch-all Element() case and renders as an error block. Add a
    `case CommentElement()` branch (suppress output entirely, per spec
    intent) or render as styled aside.

[ ] Fix InlineMarkdownStyleizer pattern loop bug
    text.py:125-146 iterates patterns sequentially but never resets
    last_end between patterns. If a later pattern matches before last_end,
    preceding text is skipped or duplicated. Fix: build a single combined
    regex and match in one pass, using named groups to identify which
    pattern matched.


Polish / Incomplete Features
-----------------------------

[ ] Block directive dispatch in the renderer
    All block directives (code, tex, table, quote) produce the same
    `<h3>Block Element</h3><pre>...</pre>` output. The directive is parsed
    correctly but ignored at render time. At minimum: code -> <pre><code>,
    quote -> <blockquote>.

[ ] CSS: inject bundled style or document tufte.css dependency
    render.py has a DefaultStyle string defined but never injected. The HTML
    links to tufte.css which must exist separately. Either inject the bundled
    style inline, or clearly document the dependency.

[ ] Implement preamble handling
    ArticleBuilder.preamble is initialized and passed to Article but never
    populated. Content before the first section break goes into an unnamed
    section instead. The preamble concept (content before the first heading)
    is in the spec but not wired up.


Dead / Broken Code to Clean Up
-------------------------------

[ ] debug.py: ElementDumper references elem.kind (doesn't exist on Element)
[ ] debug.py: HTMLFrameDumper references self.next from an old architecture
[ ] misc.py: spy() has `if True:` hardcoded, always prints debug output


Future / Extensions
--------------------

[ ] Implement blocks/ extension point
    src/blocks/__init__.py is empty. The block directive system is designed
    for pluggable renderers but nothing is plugged in. Design a clean
    interface for registering custom block handlers (e.g. code, table, tex).

[ ] Table block renderer
    Parse the space-aligned table syntax in block bodies and render as
    proper HTML <table>.

[ ] Consider adding tests
    The test/ directory has some structure but no runnable tests. Even a few
    integration tests (input .article -> expected HTML snapshot) would catch
    regressions.

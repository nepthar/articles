Todo
====

What's left, roughly in priority order. Finished items are removed; see the
git history for them.


Features
--------

[ ] Table block renderer
    `table:` blocks fall back to a preformatted block. Parse the
    space-aligned table syntax in block bodies and render as proper HTML
    <table>.

[ ] Notice blocks
    An `attn:` block that stands out, with an optional theme (warning,
    danger) and an emoji as its icon.

[ ] `tex:` block renderer
    Named in the readme as a future directive; also falls back to a
    preformatted block.

[ ] Roman numeral list markers
    decoders.py ListDecoder.ItemPatterns has a TODO for them.

[ ] Pluggable block directives
    Directives are a `match` in render.py renderBlock. If more are added,
    design a clean interface for registering custom block handlers instead.


Robustness
----------

[ ] FrameDecoder: a decoder that raises should produce an InvalidElement
    decoders.py FrameDecoder.handle has a TODO for this. Today the
    exception ends the run.

[ ] ListDecoder builds `InvalidElement("Empty list frame")` with a string
    Element asserts its spans are a list, so that path would raise if it
    were ever reached.

Todo
====

What's left, roughly in priority order. Finished items are removed; see the
git history for them.


Features
--------

[ ] Table block renderer
    `table:` blocks fall back to a preformatted block. Parse the
    space-aligned table syntax in block bodies and render as proper HTML
    <table>. A new directive is one entry in directives.py.

[ ] Notice blocks
    An `attn:` block that stands out, with an optional theme (warning,
    danger) and an emoji as its icon.

[ ] `tex:` block renderer
    Named in the readme as a future directive; also falls back to a
    preformatted block.

[ ] Roman numeral list markers
    decoders.py ItemPatterns has a TODO for them. list_items is the one
    place that reads markers, for the parser and fmt both.


Robustness
----------

[ ] FrameDecoder: a decoder that raises should produce an InvalidElement
    decoders.py FrameDecoder.handle has a TODO for this. Today the
    exception ends the run.

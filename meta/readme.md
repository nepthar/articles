Meta
====

Things like plugins for text editors to support articles, etc. Support for the article format, but not articles itself.

sublime/
--------

Syntax highlighting for `.article` files in Sublime Text 4, colored by what
the parser will read each line as: metadata, major and minor titles,
paragraphs, list items, blocks and their directives, comments, inline styles
and note markers. Lines Articles can't read are marked invalid, and a deeper
line inside a paragraph (which stays paragraph text) is marked as a warning.
`Article.sublime-settings` turns tabs into 2 spaces, as Articles counts
them, and wraps at 80 columns, with rulers where paragraph text starts and at
80.

Install by linking the folder into Sublime's packages as `Articles`:

    ln -s ~/Code/articles/meta/sublime ~/Library/Application\ Support/Sublime\ Text/Packages/Articles

`syntax_test_article.article` is Sublime's syntax test for it: open it in
Sublime and run Tools > Build.

#!/usr/bin/env python3
"""
fmt: rewrite an article in canonical form, and warn about lines the parser
will read differently from how they look.

  python3 src/fmt.py FILE              print the formatted article
  python3 src/fmt.py --write FILE...   rewrite files in place
  python3 src/fmt.py --check FILE...   exit 1 if a file isn't formatted or has warnings

Canonical form: paragraphs and list items wrapped at --width columns, one
blank line between elements, two before a major heading. Metadata, titles,
comments and blocks are kept exactly as written.

The output is parsed again and compared with the input; if the article's
content would change, the file is left alone and the difference reported.
"""

import argparse
import sys
from pathlib import Path

from articles import ArticleBuilder
from decoders import FrameDecoder, ListDecoder
from elements import BlockElement, ListElement, TitleElement
from framing import (
  BlockFrame, CommentFrame, EmptyFrame, InvalidFrame, LineFramer, ListFrame,
  MetadataFrame, ParagraphFrame,
)
from pipeline import Pipeline, RightStripCharacters
from text import NoopStyleizer

ItemPatterns = ListDecoder.ItemPatterns


def frames(text):
  return Pipeline([RightStripCharacters, LineFramer()]).process(text.splitlines())


def parse(text):
  return Pipeline([
    RightStripCharacters, LineFramer(), FrameDecoder(),
    ArticleBuilder(stylizer=NoopStyleizer()),
  ]).process(text.splitlines())[0]


def wrap(words, width, first, rest, bad_start=lambda w: False):
  """Greedy wrap; a word that would misparse at a line start joins the line above."""
  lines, cur, empty = [], first, True
  for w in words:
    if empty:
      cur += w
    elif len(cur) + 1 + len(w) <= width or bad_start(w):
      cur += ' ' + w
    else:
      lines.append(cur)
      cur = rest + w
    empty = False
  lines.append(cur)
  return lines


def is_marker(word):
  return any(p.regex.match(word + ' ') for p in ItemPatterns)


def list_items(lines):
  """(marker, words, starts_new_list) per item, following ListDecoder's rules."""
  items, pattern = [], None
  for line in lines:
    if not line:
      continue
    m = pattern.regex.match(line) if pattern else None
    other = None if m else next((p for p in ItemPatterns if p.regex.match(line)), None)
    new_list = bool(other) and bool(items)
    if other:
      pattern, m = other, other.regex.match(line)
    if m:
      items.append((line[:m.end()].strip(), line[m.end():].split(), new_list))
    elif items:
      items[-1][1].extend(line.split())
  return items


class Formatter:
  def __init__(self, width):
    self.width = width
    self.warnings = []

  def warn(self, frame, offset, msg):
    self.warnings.append((frame.start + offset, msg))

  def paragraph(self, f):
    for i, line in enumerate(f.lines):
      if line.startswith('  ') and line.strip():
        self.warn(f, i, "indented 4+ spaces inside a paragraph, so it is read as "
                  "paragraph text; put a blank line above it to make it a block")
        return ['  ' + line for line in f.lines]
    words = ' '.join(f.lines).split()
    return wrap(words, self.width, '  ', '  ', bad_start=lambda w: w == '//')

  def list(self, f):
    out = []
    for marker, words, new_list in list_items(f.lines):
      if new_list:
        out.append('')
      hang = ' ' * (3 + len(marker) + 1)
      out += wrap(words, self.width, f"   {marker} ", hang, bad_start=is_marker)
    return out

  def frame(self, f):
    match f:
      case ParagraphFrame():
        return self.paragraph(f)
      case ListFrame():
        return self.list(f)
      case InvalidFrame():
        self.warn(f, 0, "this indentation isn't one Articles knows (0 for titles, "
                  "2 for paragraphs, 3 for lists, 4 for blocks); it renders as an error")
        return list(f.lines)
      case MetadataFrame() | CommentFrame() | BlockFrame():
        return [(f.prefix or '') + line if line else '' for line in f.lines]
      case _:
        return [(f.prefix or '') + line for line in f.lines]

  def format(self, text):
    out, pending_break = [], False
    for f in frames(text):
      if isinstance(f, EmptyFrame):
        pending_break = True
        continue
      if out:
        out += ['', ''] if pending_break else ['']
      pending_break = False
      out += self.frame(f)
    return '\n'.join(line.rstrip() for line in out) + '\n'


def flat(spans):
  return ' '.join(' '.join(s.text for s in spans).split())


def content(article):
  """What the article says: the parts formatting must not change."""
  out = [('meta', tuple(article.meta.items()))]
  for n, sec in enumerate(article.sections):
    for e in sec.elements:
      match e:
        case BlockElement():
          out.append((n, 'block', e.directive, e.args, tuple(s.text for s in e.spans)))
        case ListElement():
          out.append((n, 'list', e.order_type, tuple(flat(i) for i in e.items)))
        case TitleElement():
          out.append((n, 'title', e.level, flat(e.spans)))
        case _:
          out.append((n, type(e).__name__, flat(e.spans)))
  return out


def first_difference(a, b):
  for x, y in zip(a, b):
    if x != y:
      return f"  before: {x}\n  after:  {y}"
  return f"  {len(a)} parts before, {len(b)} after"


def main():
  parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
  parser.add_argument('files', nargs='+', type=Path, metavar='FILE')
  parser.add_argument('--width', type=int, default=100, help='Wrap column (default 100)')
  mode = parser.add_mutually_exclusive_group()
  mode.add_argument('--write', action='store_true', help='Rewrite files in place')
  mode.add_argument('--check', action='store_true', help="Exit 1 if a file isn't formatted")
  args = parser.parse_args()

  status = 0
  for path in args.files:
    text = path.read_text()
    fmt = Formatter(args.width)
    result = fmt.format(text)
    for line, msg in fmt.warnings:
      print(f"{path}:{line}: warning: {msg}", file=sys.stderr)

    before, after = content(parse(text)), content(parse(result))
    if before != after:
      print(f"{path}: not formatted: the result would change the article's content\n"
            f"{first_difference(before, after)}", file=sys.stderr)
      status = 1
      continue

    if args.check:
      if result != text:
        print(f"{path}: would be reformatted", file=sys.stderr)
        status = 1
      if fmt.warnings:
        status = 1
    elif args.write:
      if result != text:
        path.write_text(result)
        print(f"{path}: reformatted", file=sys.stderr)
    else:
      sys.stdout.write(result)
  return status


if __name__ == '__main__':
  sys.exit(main())

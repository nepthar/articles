#!/usr/bin/env python3
import sys
import os
import argparse
import json

from framing import LineFramer
from pipeline import Handler, SimpleHandler, Pipeline, RightStripCharacters
from decoders import FrameDecoder
from elements import IdentifyElements, TitleElement, BreakElement, ListElement
from articles import ArticleBuilder
from render import *
from debug import *
from text import collect_prose, collect_poetry, InlineMarkdownStyleizer
from tree import TreeRenderer
from diagnose import diagnose, Modes

import logging


logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)


DebugPrinter = SimpleHandler(lambda x: print(x.debug()), "DebugPrinter")
StdoutPrinter = SimpleHandler(lambda x: print(x), "StdoutPrinter")

class ElementsPrinter(SimpleHandler):
  @staticmethod
  def function(element):
    print(f"{element.pid}: {element.attrs}")


class ItemClassFilter(Handler):
  def __init__(self, klass):
    self.klass = klass

  def handle(self, thing):
    if isinstance(thing, self.klass):
      return [thing]
    else:
      return []

  def finish(self):
    return []


class FileWriter(Handler):
  def __init__(self, output_path):
    self.output_path = output_path
    self.content = []
    
  def handle(self, content):
    self.content.append(content)
    return []
    
  def finish(self):
    with open(self.output_path, 'w') as f:
      for line in self.content:
        f.write(str(line) + '\n')
    logger.info(f"Output written to {self.output_path}")
    return []


def create_pipeline(output_file=None, fragment=False):
    """Create the main processing pipeline"""
    handlers = [
        RightStripCharacters,
        LineFramer(),
        FrameDecoder(),
        IdentifyElements(),
        ArticleBuilder(stylizer=InlineMarkdownStyleizer()),
        SimpleHTMLRenderer(fragment=fragment),
    ]

    if output_file:
        handlers.append(FileWriter(output_file))
    else:
        handlers.append(StdoutPrinter)

    return Pipeline(handlers)


def tree_lines(file):
    """The parsed article as the indented text TreeRenderer prints."""
    return Pipeline([
        RightStripCharacters,
        LineFramer(),
        FrameDecoder(),
        ArticleBuilder(stylizer=InlineMarkdownStyleizer()),
        TreeRenderer(),
    ]).process(file)


def read_source(input_file):
  """The article's text, from a file or from stdin ('-' or no file)."""
  if input_file in (None, '-'):
    return sys.stdin.read()
  with open(input_file) as file:
    return file.read()


def parse_article(text):
  return Pipeline([
    RightStripCharacters,
    LineFramer(),
    FrameDecoder(),
    ArticleBuilder(stylizer=InlineMarkdownStyleizer()),
  ]).process(text.splitlines())[0]


def main():
  parser = argparse.ArgumentParser(prog='articles', description='Process article files into HTML')
  parser.add_argument('input_file', nargs='?', help="Input article file; '-' or nothing reads stdin")
  parser.add_argument('-o', '--output', help="Output file; '-' is stdout, which is also the default when reading stdin")
  parser.add_argument('--fragment', action='store_true', help='Write only the <article>, without the page around it')
  parser.add_argument('--meta', action='store_true', help="Print the article's metadata as JSON instead of HTML")
  parser.add_argument('--tree', action='store_true', help='Print what the parser sees (sections, elements, source lines) instead of HTML')
  parser.add_argument('--diagnose', nargs='?', const='elements', choices=Modes, metavar='elements|frames',
                      help='Write an HTML page showing how each source line was read: as elements (default) or as frames')
  parser.add_argument('-d', '--debug', action='store_true', help='Enable debug logging')

  args = parser.parse_args()

  if args.debug:
    logging.getLogger().setLevel(logging.DEBUG)

  input_file = args.input_file
  from_stdin = input_file in (None, '-')

  if not from_stdin and not os.path.exists(input_file):
    logger.error(f"Input file not found: {input_file}")
    return 1

  text = read_source(input_file)

  if args.meta:
    print(json.dumps(parse_article(text).meta, indent=2, ensure_ascii=False))
    return 0

  if args.tree:
    print('\n'.join(tree_lines(text.splitlines())))
    return 0

  output_file = args.output
  if args.diagnose:
    name = 'stdin' if from_stdin else os.path.basename(input_file)
    page = diagnose(text, args.diagnose, name)
    if not output_file and not from_stdin:
      output_file = os.path.splitext(input_file)[0] + '.diagnose.html'
    if output_file in (None, '-'):
      sys.stdout.write(page)
    else:
      with open(output_file, 'w') as f:
        f.write(page)
      print(output_file)
    return 0

  if not output_file and not from_stdin:
    # Default output file is the same name with .html extension
    output_file = os.path.splitext(input_file)[0] + '.html'
  if output_file == '-':
    output_file = None

  pipeline = create_pipeline(output_file, fragment=args.fragment)
  pipeline.process(text.splitlines())

  return 0


if __name__ == "__main__":
  sys.exit(main())

import re


class KeyValue:
  r"""
  Key<>Value pairs with strict rules for simplicitiy.
  1. Keys must be \w(alphanumeric or underscore) chars or a period
  2. Values can't contain newline characters and must be present (for
     boolean things, use "key: true" or similar)
  3. Format is key: value. The ': ' is specifically looked for
  """

  # https://regexr.com
  KVRegex = re.compile(r'^([\w\.]+): (.*)$')

  Invalid = (None, None)

  @staticmethod
  def extract(line):
    ex = KeyValue.KVRegex.match(line)
    if ex:
      return ex.groups()
    else:
      return KeyValue.Invalid

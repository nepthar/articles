# workspace.sh // Common Vars & Operations

workspace="articles"

# This file is designed to work with shell tools, but it can be used
# without them by sourcing this directly. If used with shell tools, the
# commands prefixed with 'articles' will be run from the same dir as
# this file in a subshell.

articles.test-basic() {
  mkdir -p ./output && python3 ./src -o ./output/basic.html ./samples/basic.article
}

articles.test() {
  python3 ./test/run.py
}

articles.unused-code()
{
  python3 -m vulture src
}

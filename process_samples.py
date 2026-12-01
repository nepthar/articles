#!/usr/bin/env python3
"""
Render every sample, brainstorm and render-test article into output/, write an
index page linking each one next to its source, and open it in a browser.

  python3 process_samples.py                 plain Tufte CSS, then open the index
  python3 process_samples.py --theme DIR     also apply a theme's stylesheets
  python3 process_samples.py --no-open       render only

A theme is a folder of stylesheets (and whatever they load, such as fonts)
meant to sit on top of tufte.css, like the blog's theme/ folder. Its files are
copied into output/, and every .css file in it is linked after tufte.css.
"""

import argparse
import html
import re
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
SOURCES = ["samples", "brainstorm", "test/render_cases"]
FONTS = ROOT.parent / "tufte-css" / "et-book"


def page(title: str, body: str, stylesheets: list[str]) -> str:
  links = "\n".join(f'  <link rel="stylesheet" href="{s}"/>' for s in stylesheets)
  return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>{title}</title>
{links}
</head>
<body>
{body}
</body>
</html>
"""


def render(article: Path, stylesheets: list[str]) -> tuple[Path, str | None]:
  """Render one article; return its output path and an error, if any."""
  rel = article.relative_to(ROOT)
  out = OUTPUT / f"{str(rel.parent).replace('/', '-')}-{article.stem}.html"
  done = subprocess.run(
    [sys.executable, str(ROOT / "src"), "--fragment", "-o", str(out), str(article)],
    capture_output=True,
    text=True,
  )
  if done.returncode:
    lines = done.stderr.strip().splitlines()
    return out, lines[-1] if lines else f"exit {done.returncode}"
  fragment = out.read_text()
  title = re.search(r"<h1>(.*?)</h1>", fragment)
  out.write_text(page(title.group(1) if title else article.stem, fragment, stylesheets))
  return out, None


def index(results, stylesheets: list[str], theme: Path | None) -> str:
  rows = []
  for folder in SOURCES:
    rows.append(f"<h2>{html.escape(folder)}</h2><ul>")
    for article, out, error in results:
      if str(article.relative_to(ROOT).parent) != folder:
        continue
      src = f"../{article.relative_to(ROOT)}"
      name = html.escape(article.name)
      if error:
        rows.append(
          f'<li><a href="{src}">{name}</a> &mdash; '
          f"<b>failed:</b> {html.escape(error)}</li>"
        )
      else:
        rows.append(
          f'<li><a href="{out.name}">{name}</a> '
          f'<small>(<a href="{src}">source</a>)</small></li>'
        )
    rows.append("</ul>")
  look = f"theme {html.escape(str(theme))}" if theme else "plain Tufte CSS"
  body = (
    "<article>\n<h1>Articles samples</h1>\n"
    f'<p class="subtitle">Rendered by process_samples.py with {look}</p>\n'
    f"<section>\n{chr(10).join(rows)}\n</section>\n</article>"
  )
  return page("Articles samples", body, stylesheets)


def apply_theme(theme: Path) -> list[str]:
  """Copy a theme into output/ and return its stylesheets, tufte.css excluded."""
  if not theme.is_dir():
    raise SystemExit(f"--theme {theme} is not a folder.")
  shutil.copytree(
    theme, OUTPUT, dirs_exist_ok=True,
    ignore=shutil.ignore_patterns("tufte.css", "*.html"),
  )
  sheets = sorted(p.name for p in theme.glob("*.css") if p.name != "tufte.css")
  if not sheets:
    raise SystemExit(f"--theme {theme} has no .css files to apply.")
  return sheets


def main() -> int:
  parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
  parser.add_argument("--theme", type=Path, metavar="DIR",
                      help="A folder of stylesheets to apply on top of tufte.css")
  parser.add_argument("--no-open", action="store_true", help="Don't open a browser")
  args = parser.parse_args()
  theme = args.theme.expanduser().resolve() if args.theme else None

  OUTPUT.mkdir(exist_ok=True)
  shutil.copy(ROOT / "tufte.css", OUTPUT / "tufte.css")
  stylesheets = ["tufte.css"]
  if theme:
    stylesheets += apply_theme(theme)
  elif FONTS.is_dir():
    shutil.copytree(FONTS, OUTPUT / "et-book", dirs_exist_ok=True)
  else:
    print(f"note: no fonts at {FONTS}; pages fall back to Palatino/Georgia")

  results = []
  for folder in SOURCES:
    for article in sorted((ROOT / folder).glob("*.article")):
      out, error = render(article, stylesheets)
      results.append((article, out, error))
      status = "FAIL" if error else "ok  "
      line = f"{status} {article.relative_to(ROOT)} -> {out.relative_to(ROOT)}"
      print(f"{line}\n     {error}" if error else line)

  index_page = OUTPUT / "index.html"
  index_page.write_text(index(results, stylesheets, theme))
  failed = sum(1 for _, _, e in results if e)
  print(f"\nStyles: {', '.join(stylesheets)}")
  print(f"{len(results) - failed} rendered, {failed} failed. Index: {index_page}")

  if not args.no_open:
    webbrowser.open(index_page.as_uri())
  return 1 if failed else 0


if __name__ == "__main__":
  sys.exit(main())

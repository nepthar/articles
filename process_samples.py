#!/usr/bin/env python3
"""
Render every sample, brainstorm and render-test article into output/, write an
index page linking each one next to its source, and open it in a browser.

  python3 process_samples.py            render, then open output/index.html
  python3 process_samples.py --no-open  render only
"""

import argparse
import html
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "output"
SOURCES = ["samples", "brainstorm", "test/render_cases"]
FONTS = ROOT.parent / "tufte-css" / "et-book"


def render(article: Path) -> tuple[Path, str | None]:
  """Render one article; return its output path and an error, if any."""
  rel = article.relative_to(ROOT)
  out = OUTPUT / f"{str(rel.parent).replace('/', '-')}-{article.stem}.html"
  done = subprocess.run(
    [sys.executable, str(ROOT / "src"), "-o", str(out), str(article)],
    capture_output=True,
    text=True,
  )
  if done.returncode:
    lines = done.stderr.strip().splitlines()
    return out, lines[-1] if lines else f"exit {done.returncode}"
  return out, None


def index(results) -> str:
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
  body = "\n".join(rows)
  return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>Articles samples</title>
  <link rel="stylesheet" href="tufte.css"/>
</head>
<body>
<article>
<h1>Articles samples</h1>
<p class="subtitle">Rendered by process_samples.py</p>
<section>
{body}
</section>
</article>
</body>
</html>
"""


def main() -> int:
  parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
  parser.add_argument("--no-open", action="store_true", help="Don't open a browser")
  args = parser.parse_args()

  OUTPUT.mkdir(exist_ok=True)
  shutil.copy(ROOT / "tufte.css", OUTPUT / "tufte.css")
  if FONTS.is_dir():
    shutil.copytree(FONTS, OUTPUT / "et-book", dirs_exist_ok=True)
  else:
    print(f"note: no fonts at {FONTS}; pages fall back to Palatino/Georgia")

  results = []
  for folder in SOURCES:
    for article in sorted((ROOT / folder).glob("*.article")):
      out, error = render(article)
      results.append((article, out, error))
      status = "FAIL" if error else "ok  "
      line = f"{status} {article.relative_to(ROOT)} -> {out.relative_to(ROOT)}"
      print(f"{line}\n     {error}" if error else line)

  page = OUTPUT / "index.html"
  page.write_text(index(results))
  failed = sum(1 for _, _, e in results if e)
  print(f"\n{len(results) - failed} rendered, {failed} failed. Index: {page}")

  if not args.no_open:
    webbrowser.open(page.as_uri())
  return 1 if failed else 0


if __name__ == "__main__":
  sys.exit(main())

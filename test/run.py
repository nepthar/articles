#!/usr/bin/env python3
import sys, os
from pathlib import Path

test_dir = Path(__file__).parent
src_dir = test_dir.parent / 'src'
sys.path.insert(0, str(src_dir))
sys.path.insert(0, str(test_dir))

from helpers import parse, render, tree
from fmt import Formatter, content
import difflib
import importlib.util


def show_diff(actual, expected):
    if actual.meta != expected.meta:
        print(f"  meta: actual={actual.meta}, expected={expected.meta}")
    n_act, n_exp = len(actual.sections), len(expected.sections)
    if n_act != n_exp:
        print(f"  sections: actual={n_act}, expected={n_exp}")
    for i, (a, e) in enumerate(zip(actual.sections, expected.sections)):
        if a == e:
            continue
        n_ae, n_ee = len(a.elements), len(e.elements)
        if n_ae != n_ee:
            print(f"  section[{i}] elements: actual={n_ae}, expected={n_ee}")
        for j, (ae, ee) in enumerate(zip(a.elements, e.elements)):
            if ae != ee:
                print(f"  section[{i}].element[{j}]:")
                print(f"    actual:   {ae.debug()}")
                print(f"    expected: {ee.debug()}")


def run_tests():
    passed = failed = 0

    for py_file in sorted(test_dir.glob('*.py')):
        if py_file.stem in ('helpers', 'run'):
            continue
        article_file = py_file.with_suffix('.article')
        if not article_file.exists():
            print(f"SKIP  {py_file.stem}: no .article file found")
            continue

        spec = importlib.util.spec_from_file_location(py_file.stem, py_file)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        expected = mod.expected()
        actual = parse(article_file.read_text())

        if actual == expected:
            print(f"PASS  {py_file.stem}")
            passed += 1
        else:
            print(f"FAIL  {py_file.stem}")
            show_diff(actual, expected)
            failed += 1

    snapshots = [(f, render) for f in sorted((test_dir / 'render_cases').glob('*.html'))] \
        + [(f, tree) for f in sorted((test_dir / 'render_cases').glob('*.tree'))]
    for snapshot, view in snapshots:
        name = f"render_cases/{snapshot.name}"
        expected = snapshot.read_text()
        actual = view(snapshot.with_suffix('.article').read_text())
        if actual == expected:
            print(f"PASS  {name}")
            passed += 1
        else:
            print(f"FAIL  {name}")
            diff = difflib.unified_diff(
                expected.splitlines(), actual.splitlines(),
                'expected', 'actual', lineterm='')
            print('\n'.join(f"  {line}" for line in diff))
            failed += 1

    for case in sorted((test_dir / 'fmt_cases').glob('*.article')):
        name = f"fmt_cases/{case.stem}"
        text = case.read_text()
        expected = case.with_suffix('.expected').read_text()
        warnings_file = case.with_suffix('.warnings')
        want_warnings = warnings_file.read_text() if warnings_file.exists() else ''
        f = Formatter(40)
        actual = f.format(text)
        got_warnings = ''.join(f"{n}: {m}\n" for n, m in f.warnings)
        problems = []
        if actual != expected:
            diff = difflib.unified_diff(expected.splitlines(), actual.splitlines(),
                                        'expected', 'actual', lineterm='')
            problems.append('\n'.join(f"  {line}" for line in diff))
        if got_warnings != want_warnings:
            problems.append(f"  warnings expected:\n{want_warnings}  got:\n{got_warnings}")
        if Formatter(40).format(expected) != expected:
            problems.append("  formatting the expected output again changes it")
        if content(parse(text)) != content(parse(actual)):
            problems.append("  formatting changed the article's content")
        if problems:
            print(f"FAIL  {name}")
            print('\n'.join(problems))
            failed += 1
        else:
            print(f"PASS  {name}")
            passed += 1

    # A decoder that raises doesn't end the run: its frame becomes an
    # InvalidElement carrying the error, and the rest is read as usual.
    import decoders, logging
    from framing import ParagraphFrame
    from elements import InvalidElement, TitleElement

    class Broken:
        def decode(self, frame):
            raise ValueError("broken on purpose")

    working = decoders.Decoders[ParagraphFrame]
    decoders.Decoders[ParagraphFrame] = Broken()
    logging.disable(logging.WARNING)
    try:
        got = parse("Title\n\n  A paragraph.\n\nNext\n").sections[0].elements
    finally:
        decoders.Decoders[ParagraphFrame] = working
        logging.disable(logging.NOTSET)
    ok = [type(e) for e in got] == [TitleElement, InvalidElement, TitleElement] \
        and isinstance(got[1].exception, ValueError) and got[1].source == (3, 3)
    print(f"{'PASS' if ok else 'FAIL'}  decoder failure becomes an InvalidElement")
    passed, failed = passed + ok, failed + (not ok)

    print(f"\n{passed} passed, {failed} failed")
    return failed


if __name__ == '__main__':
    sys.exit(run_tests())

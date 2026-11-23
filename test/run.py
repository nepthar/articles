#!/usr/bin/env python3
import sys, os
from pathlib import Path

test_dir = Path(__file__).parent
src_dir = test_dir.parent / 'src'
sys.path.insert(0, str(src_dir))
sys.path.insert(0, str(test_dir))

from helpers import parse, render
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
        if py_file.stem in ('helpers', 'article', 'run'):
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

    for html_file in sorted((test_dir / 'render_cases').glob('*.html')):
        name = f"render_cases/{html_file.stem}"
        expected = html_file.read_text()
        actual = render(html_file.with_suffix('.article').read_text())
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

    print(f"\n{passed} passed, {failed} failed")
    return failed


if __name__ == '__main__':
    sys.exit(run_tests())

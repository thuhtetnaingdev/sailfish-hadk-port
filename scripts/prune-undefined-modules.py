#!/usr/bin/env python3
"""Drop leftover test-helper modules whose dependencies are not synced.

Usage: prune-undefined-modules.py <android-tree> <soong-log>

Soong reports every module that depends on an undefined module during the
build-graph check, for example:

  error: packages/.../Android.bp:22:1: "ApexInstallHelper" depends on undefined module "tradefed".

Only host-side test helpers are removed. If a production module depends on a
missing library, refuse to remove it and fail so the real dependency can be
fixed instead of cascading deletions through the product libraries.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ERROR_RE = re.compile(
    r'error: ([^\s:]+Android\.bp):\d+:\d+: "([^"]+)" depends on undefined module "([^"]+)"'
)
TEST_PATH_RE = re.compile(
    r"(^|/)(tests?|testing|cts|atest|asuite|tradefed|benchmarks?|fuzz(ing)?|"
    r"robolectric|junit|platform_testing|suite_harness|non-cts[^/]*)(/|$)",
    re.IGNORECASE,
)
TEST_NAME_RE = re.compile(
    r"(^|[-_])(tests?|tester|testing|tradefed|benchmark|fuzz|junit)([-_]|$)|"
    r"Tests?Host|Tradefed|Junit|Robolectric|NonCts",
    re.IGNORECASE,
)


def is_disposable_test_helper(rel_path: str, module: str) -> bool:
    return bool(TEST_PATH_RE.search(rel_path) or TEST_NAME_RE.search(module))


def top_level_blocks(text: str):
    """Yield (start, end) for each top-level `type { ... }` block."""
    i = 0
    n = len(text)
    depth = 0
    start = None
    while i < n:
        c = text[i]
        if c == "/" and i + 1 < n and text[i + 1] == "/":
            j = text.find("\n", i)
            i = n if j < 0 else j + 1
            continue
        if c == "/" and i + 1 < n and text[i + 1] == "*":
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == '"':
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        if c == "{":
            if depth == 0:
                start = text.rfind("\n", 0, i) + 1
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and start is not None:
                yield start, i + 1
                start = None
        i += 1


def remove_modules(path: Path, wanted: set[str]) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    ranges = []
    removed = []
    for start, end in top_level_blocks(text):
        block = text[start:end]
        match = re.search(r'(?m)^\s*name:\s*"([^"]+)"', block)
        if match and match.group(1) in wanted:
            ranges.append((start, end))
            removed.append(match.group(1))
    if not ranges:
        return []
    out = []
    last = 0
    for start, end in ranges:
        out.append(text[last:start])
        nl = text.find("\n", end)
        last = len(text) if nl < 0 else nl + 1
    out.append(text[last:])
    path.write_text("".join(out), encoding="utf-8", errors="surrogateescape")
    return removed


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    root = Path(sys.argv[1]).resolve()
    log = Path(sys.argv[2]).read_text(encoding="utf-8", errors="replace")
    log = re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", log)
    failures: dict[Path, set[str]] = {}
    blocked: list[str] = []
    for match in ERROR_RE.finditer(log):
        bp_rel, module, missing = match.groups()
        bp = root / bp_rel
        if not bp.is_file():
            print(f"warning: {bp_rel} referenced by Soong log is missing", file=sys.stderr)
            continue
        if not is_disposable_test_helper(bp_rel, module):
            blocked.append(f'{module} ({bp_rel}) -> missing {missing}')
            continue
        failures.setdefault(bp, set()).add(module)
    if blocked:
        print("refusing to prune non-test modules:", file=sys.stderr)
        for item in sorted(set(blocked)):
            print(f"  {item}", file=sys.stderr)
        return 2
    if not failures:
        print("no undefined-module errors found")
        return 1
    total = 0
    for bp, names in sorted(failures.items()):
        removed = remove_modules(bp, names)
        for name in sorted(removed):
            print(f"removed test helper {name} from {bp.relative_to(root)}")
        left = names - set(removed)
        if left:
            print(f"error: could not remove {sorted(left)} from {bp}", file=sys.stderr)
            return 2
        total += len(removed)
    print(f"removed {total} test-helper module(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Drop Soong modules that reference CTS/MTS defaults we do not sync.

Deleting the whole project directory is too blunt: external/skia keeps its
graphics code and test modules in one Android.bp, so removing that file breaks
the HAL build. Remove only the top-level module blocks that reference a missing
suite default, and keep everything else.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

TOKENS = (
    "csuite_test",
    "cts_defaults",
    "mts_defaults",
    "tradefed_defaults",
    "cuttlefish_guest_only",
    "mts-target-sdk-version-current",
    "tradefed_errorprone_defaults",
    "service_fuzzer_defaults",
    "fuzzer_disable_leaks",
    "cronet_native_unittests_defaults",
    "libart-gtest-defaults",
    "art_standalone_test_defaults",
    "libmediautils_tests_config",
)


def is_test_block(block: str) -> bool:
    """True for test, fuzz and benchmark module types or testonly modules."""
    header = block.split("{", 1)[0].strip()
    kind = header.split()[0] if header.split() else ""
    if kind in {"bootstrap_go_package", "soong_config_module_type"}:
        # These define build types or real Go packages even when their name
        # mentions tests. Removing them breaks every module that uses the type.
        return False
    if kind in {"test_suites"} or kind.endswith(
        (
            "_test",
            "_tests",
            "_test_host",
            "_tests_host",
            "_fuzzer",
            "_fuzz",
            "_fuzz_host",
            "_benchmark",
        )
    ):
        return True
    if "testonly: true" in block:
        return True
    if kind.endswith("_defaults"):
        # Several production modules use a defaults module whose name mentions
        # tests (fmtlib-non-test-defaults, dav1d_test_defaults, ...). Only drop
        # a defaults module when it references a missing suite below.
        return False
    match = re.search(r'name:\s*"([^"]+)"', block)
    if not match:
        return False
    name = match.group(1)
    if re.search(r"non[-_]test", name, re.IGNORECASE):
        # e.g. fmtlib-non-test-defaults is the production configuration.
        return False
    # Unambiguous suite words may appear anywhere in the module name.
    if re.search(r"(benchmark|gtest|fuzz)", name, re.IGNORECASE):
        return True
    # "test" must be a whole word: common names such as *-latest contain it.
    return bool(
        re.search(
            r"(^|[-_])(test|tests|tester|testers|unittest|unittests)([-_]|$)",
            name,
            re.IGNORECASE,
        )
    )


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


def prune(path: Path) -> bool:
    text = path.read_text(encoding="utf-8", errors="surrogateescape")
    drop = []
    for start, end in top_level_blocks(text):
        block = text[start:end]
        if is_test_block(block):
            drop.append((start, end))
            continue
        if not any(t in block for t in TOKENS):
            continue
        if any(f'name: "{t}"' in block for t in TOKENS):
            # Keep a definition of the default itself.
            continue
        drop.append((start, end))
    if not drop:
        return False
    out = []
    last = 0
    for start, end in drop:
        out.append(text[last:start])
        nl = text.find("\n", end)
        last = len(text) if nl < 0 else nl + 1
    out.append(text[last:])
    new = "".join(out)
    if new == text:
        return False
    path.write_text(new, encoding="utf-8", errors="surrogateescape")
    print(f"pruned {len(drop)} test module(s) from {path}")
    return True


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    changed = 0
    for bp in root.rglob("Android.bp"):
        if ".repo" in bp.parts or "out" in bp.parts:
            continue
        if prune(bp):
            changed += 1
    print(f"pruned test modules in {changed} Android.bp file(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

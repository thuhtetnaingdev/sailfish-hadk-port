#!/usr/bin/env python3
"""Skip merged test-stub modules for non-updatable framework libraries.

The frogger product does not build framework tests, but the merged test stubs
pull in per-library test API modules that several libraries do not generate.
Removing the two merged-stub calls keeps the HAL build free of those test-only
dependencies.
"""
from __future__ import annotations

import sys
from pathlib import Path

CALLS = (
    "createMergedTestStubsForNonUpdatableModules(ctx)",
    "createMergedTestExportableStubsForNonUpdatableModules(ctx)",
)


def main() -> int:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "frameworks/base/api/api.go")
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    removed = 0
    out = []
    for line in lines:
        if any(call in line for call in CALLS):
            removed += 1
            continue
        out.append(line)
    if removed != len(CALLS):
        print(f"expected {len(CALLS)} merged test stub calls, found {removed}", file=sys.stderr)
        return 1
    path.write_text("".join(out), encoding="utf-8")
    print(f"disabled {removed} merged test stub calls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

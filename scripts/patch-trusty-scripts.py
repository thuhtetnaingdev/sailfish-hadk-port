#!/usr/bin/env python3
"""Remove the disabled Trusty TEE packaging genrule that needs android-emulator."""
from __future__ import annotations

import sys
from pathlib import Path

GENRULE_NAME = "trusty_tee_package"


def remove_genrule(path: Path, name: str) -> bool:
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    try:
        idx = next(i for i, line in enumerate(lines) if f'name: "{name}"' in line)
    except StopIteration:
        return False
    try:
        start = next(i for i in range(idx, -1, -1) if lines[i].strip() == "genrule {")
    except StopIteration:
        raise SystemExit(f"could not locate genrule start for {name}")
    depth = 0
    end = None
    for j in range(start, len(lines)):
        depth += lines[j].count("{") - lines[j].count("}")
        if j > start and depth == 0:
            end = j
            break
    if end is None:
        raise SystemExit(f"unbalanced genrule block for {name}")
    del lines[start : end + 1]
    path.write_text("".join(lines), encoding="utf-8")
    return True


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    bp = root / "trusty/vendor/google/aosp/scripts/Android.bp"
    if not bp.is_file():
        raise SystemExit(f"missing {bp}")
    changed = remove_genrule(bp, GENRULE_NAME)
    print(f"trusty_tee_package removed: {changed}")


if __name__ == "__main__":
    main()

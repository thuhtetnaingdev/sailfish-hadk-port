#!/usr/bin/env python3
"""Use the saved resolved manifest instead of querying pruned repo metadata.

prepare-source.sh removes .repo/project-objects and .repo/projects to save disk
space, which makes `repo manifest -r` fail near the end of the partition-image
build. The resolved manifest saved by sync-source.sh contains the same
projects and revisions, so point the build rules at it instead.
"""
from __future__ import annotations

import sys
from pathlib import Path


def replace_exact(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if new in text:
        print(f"already patched {path}")
        return
    if old not in text:
        raise SystemExit(f"expected text not found in {path}:\n{old}")
    if text.count(old) != 1:
        raise SystemExit(f"expected text occurs more than once in {path}:\n{old}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"patched {path}")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

    replace_exact(
        root / "vendor/lineage/build/tasks/build-manifest_xml.mk",
        'REPO_TRACE=0 python3 .repo/repo/repo manifest -o - -r | grep -Ev "proprietary_$(MANIFEST_EXCLUDES)" > $@',
        'grep -Ev "proprietary_$(MANIFEST_EXCLUDES)" /build/state/pinned.xml > $@',
    )
    replace_exact(
        root / "vendor/lineage/build/tasks/kernel.mk",
        "\t\tpython3 $(BUILD_TOP)/.repo/repo/repo manifest -o - -r \\\n",
        "\t\tcat /build/state/pinned.xml \\\n",
    )


if __name__ == "__main__":
    main()

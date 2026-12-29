#!/usr/bin/env python3
"""Drop the unused rewrapper reference from ART's generated run-test modules.

The rewrapper binary lives in prebuilts/remoteexecution-client (~7 GB), which
is not synced for this port and is only used when executing ART run-tests.
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    bp = root / "art/test/Android.run-test.bp"
    if not bp.is_file():
        raise SystemExit(f"missing {bp}")
    text = bp.read_text(encoding="utf-8")
    updated = text.replace('    "--rewrapper $(location rewrapper) " +\n', "")
    updated = updated.replace('        "rewrapper",\n', "")
    if "rewrapper" in updated:
        raise SystemExit(f"unexpected rewrapper reference remains in {bp}")
    bp.write_text(updated, encoding="utf-8")
    print("removed rewrapper references from art/test/Android.run-test.bp")


if __name__ == "__main__":
    main()

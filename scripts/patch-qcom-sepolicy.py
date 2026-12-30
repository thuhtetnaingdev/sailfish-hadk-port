#!/usr/bin/env python3
"""Drop a Qualcomm sepolicy rule that Android 16 now neverallows.

system/sepolicy/private/dumpstate.te starts a neverallow for dumpstate calling
vold with board API 202604, while device/qcom/sepolicy still adds
`binder_call(dumpstate, vold)` in generic/private/dumpstate.te. The platform
already provides a dontaudit for that call, so remove the conflicting allow.
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    path = root / "device/qcom/sepolicy/generic/private/dumpstate.te"
    text = path.read_text(encoding="utf-8")
    allow = "binder_call(dumpstate, vold)\n"
    if allow not in text:
        print(f"already patched {path}")
        return
    replacement = (
        "# Android 16 neverallows dumpstate calling vold; keep the platform dontaudit.\n"
    )
    if "# Android 16 neverallows dumpstate calling vold" not in text:
        text = text.replace("# Allow dumpstate to make binder calls to vold\n", "", 1)
        text = text.replace(allow, replacement, 1)
    else:
        text = text.replace(allow, "", 1)
    path.write_text(text, encoding="utf-8")
    print(f"patched {path}")


if __name__ == "__main__":
    main()

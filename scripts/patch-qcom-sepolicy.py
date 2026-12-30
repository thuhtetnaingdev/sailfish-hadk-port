#!/usr/bin/env python3
"""Fix Qualcomm sepolicy conflicts with Android 16 platform policy.

1. system/sepolicy/private/dumpstate.te starts a neverallow for dumpstate
   calling vold with board API 202604, while device/qcom/sepolicy still adds
   `binder_call(dumpstate, vold)`. The platform already provides a dontaudit
   for that call, so remove the conflicting allow.

2. The 202604 platform genfs compatibility file labels /class/typec as
   sysfs_typec, while the Qualcomm vendor policy still maps the same path to
   vendor_sysfs_usb_c. Remove the duplicate top-level vendor mapping and keep
   the more specific /class/typec/usbc0 mapping.
"""
from __future__ import annotations

import sys
from pathlib import Path


def patch_dumpstate(root: Path) -> None:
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


def patch_typec_genfs(root: Path) -> None:
    path = (
        root
        / "device/qcom/sepolicy_vndr/sm8650/generic/vendor/common/genfs_contexts"
    )
    text = path.read_text(encoding="utf-8")
    old = (
        "genfscon sysfs /class/typec                                             "
        "u:object_r:vendor_sysfs_usb_c:s0\n"
    )
    if old not in text:
        print(f"already patched {path}")
        return
    new = (
        "# Android 16 platform policy labels /class/typec as sysfs_typec.\n"
        "# The more specific /class/typec/usbc0 mapping below is kept.\n"
    )
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"patched {path}")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    patch_dumpstate(root)
    patch_typec_genfs(root)


if __name__ == "__main__":
    main()

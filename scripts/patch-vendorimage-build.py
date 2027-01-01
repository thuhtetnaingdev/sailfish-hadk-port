#!/usr/bin/env python3
"""Restore full vendorimage dependency/install rules for packaging.

The HADK hybris patch reduces the vendorimage target to product copy files and
kernel modules so it skips installing normal vendor modules. Frogger's Stage 2
droid-system package needs the full vendor tree (including vendor/bin/hw), so
restore the stock vendorimage target dependencies and build command.
"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    path = root / "build/make/core/Makefile"
    text = path.read_text(encoding="utf-8")
    old = """$(INSTALLED_VENDORIMAGE_TARGET): \\
    $(INTERNAL_USERIMAGES_DEPS) \\
    $(ALL_PRODUCT_COPY_FILES) \\
    $(INTERNAL_VENDORIMAGE_KERNEL_MODULES) \\
    $(RECOVERY_FROM_BOOT_PATCH) \\
    $(vendorimage_intermediates)/file_list.txt
"""
    new = """$(INSTALLED_VENDORIMAGE_TARGET): \\
    $(INTERNAL_USERIMAGES_DEPS) \\
    $(INTERNAL_VENDORIMAGE_FILES) \\
    $(INSTALLED_FILES_FILE_VENDOR) \\
    $(RECOVERY_FROM_BOOT_PATCH) \\
    $(vendorimage_intermediates)/file_list.txt
\t$(build-vendorimage-target)
"""
    if new in text:
        print(f"already patched {path}")
        return
    if old not in text:
        raise SystemExit(f"expected patched vendorimage rule not found in {path}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"restored full vendorimage build rule in {path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Make the pinned libhybris Android.mk files understand Android 16.

Android 16 reports PLATFORM_VERSION=Baklava instead of a numeric release, so
libhybris' shell comparisons either error out or select ancient legacy
branches. Pin the numeric version used by its Android.mk checks to 16, and
define the media module's feature flags before their first use.
"""
from __future__ import annotations

import sys
from pathlib import Path


def replace_exact(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if old not in text:
        raise SystemExit(f"expected text not found in {path}:\n{old}")
    if text.count(old) != 1:
        raise SystemExit(f"expected text occurs more than once in {path}:\n{old}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    print(f"patched {path}")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    compat = root / "external/libhybris/compat"

    numeric_version = """# Android 16 reports PLATFORM_VERSION=Baklava; libhybris checks need numbers.
ANDROID_VERSION_MAJOR := 16
ANDROID_VERSION_MINOR := 0
ANDROID_VERSION_PATCH := 0
"""

    replace_exact(
        compat / "Android.common.mk",
        """# define ANDROID_VERSION MAJOR, MINOR and PATCH

ANDROID_VERSION_MAJOR := $(word 1, $(subst ., , $(PLATFORM_VERSION)))
ANDROID_VERSION_MINOR := $(word 2, $(subst ., , $(PLATFORM_VERSION)))
ANDROID_VERSION_PATCH := $(word 3, $(subst ., , $(PLATFORM_VERSION)))

ifeq ($(ANDROID_VERSION_MINOR),)
    ANDROID_VERSION_MINOR := 0
endif
ifeq ($(ANDROID_VERSION_PATCH),)
    ANDROID_VERSION_PATCH := 0
endif
""",
        numeric_version,
    )

    hwc2 = compat / "hwc2/Android.mk"
    hwc2_text = hwc2.read_text(encoding="utf-8")
    start = hwc2_text.index("# define ANDROID_VERSION MAJOR, MINOR and PATCH")
    end = hwc2_text.index("LOCAL_PATH:= $(call my-dir)", start)
    hwc2.write_text(hwc2_text[:start] + numeric_version + "\n" + hwc2_text[end:], encoding="utf-8")
    print(f"patched {hwc2}")

    media = compat / "media/Android.mk"
    flags = """IS_ANDROID_5 := $(shell test $(ANDROID_VERSION_MAJOR) -ge 5 && echo true)
IS_ANDROID_8 := $(shell test $(ANDROID_VERSION_MAJOR) -ge 8 && echo true)
IS_ANDROID_10 := $(shell test $(ANDROID_VERSION_MAJOR) -ge 10 && echo true)
IS_ANDROID_11 := $(shell test $(ANDROID_VERSION_MAJOR) -ge 11 && echo true)
"""
    replace_exact(
        media,
        "include $(CLEAR_VARS)\ninclude $(LOCAL_PATH)/../Android.common.mk\n\nifeq ($(CAMERA_SERVICE_WANT_UBUNTU_HEADERS),1)",
        "include $(CLEAR_VARS)\ninclude $(LOCAL_PATH)/../Android.common.mk\n\n" + flags + "\nifeq ($(CAMERA_SERVICE_WANT_UBUNTU_HEADERS),1)",
    )
    replace_exact(
        media,
        "\n" + flags + "\nifeq ($(IS_ANDROID_5),true)",
        "\nifeq ($(IS_ANDROID_5),true)",
    )

    # libhybris mistypes LOCAL_STATIC_LIBRARIES as "static_libraries"; with the
    # Android 10+ branches now selected, that dropped libskia, libgtest and
    # libgtest_main from the input compatibility layer and its test.
    input_mk = compat / "input/Android.mk"
    text = input_mk.read_text(encoding="utf-8")
    if "static_libraries" not in text:
        raise SystemExit(f"expected static_libraries typo not found in {input_mk}")
    input_mk.write_text(text.replace("static_libraries", "LOCAL_STATIC_LIBRARIES"), encoding="utf-8")
    print(f"patched {input_mk}")


if __name__ == "__main__":
    main()

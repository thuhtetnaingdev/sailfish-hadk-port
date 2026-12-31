#!/usr/bin/env python3
"""Make droidmedia and hybris-boot understand Android 16.

On Android 16 PLATFORM_VERSION is the codename "Baklava" instead of a numeric
release. Both projects feed PLATFORM_VERSION into shell `test` comparisons, so
every version check errors and selects the wrong legacy branch. Normalize the
codename to a numeric version before those checks. Also skip the obsolete
audioflingerglue target when its project is not part of the hybris manifest.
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


def patch_droidmedia_services(root: Path) -> None:
    services_h = root / "external/droidmedia/services/services_16_0_0.h"
    text = services_h.read_text(encoding="utf-8")
    old_sig = "    status_t setTransactionState(TransactionState&&) {\n"
    new_sig = "    status_t setTransactionState(TransactionState&&, const sp<IBinder>&) {\n"
    if old_sig in text:
        text = text.replace(old_sig, new_sig, 1)
    elif new_sig not in text:
        raise SystemExit(f"setTransactionState signature not found in {services_h}")

    start = "#include <processinfo/IProcessInfoService.h>\n"
    end = "#include <batterystats/IBatteryStats.h>\n"
    if start in text:
        block_start = text.index(start)
        block_end = text.index(end, block_start)
        replacement = """#include <android/os/IProcessInfoService.h>
#include <android/os/BnProcessInfoService.h>

class FakeProcessInfoService : public BinderService<FakeProcessInfoService>,
                               public android::os::BnProcessInfoService
{
public:
    static char const *getServiceName() {
        return "processinfo";
    }

    ::android::binder::Status getProcessStatesFromPids(
            const ::std::vector<int32_t>& pids,
            ::std::vector<int32_t>* states) override {
        states->assign(pids.size(), 0);
        return ::android::binder::Status::ok();
    }

    ::android::binder::Status getProcessStatesAndOomScoresFromPids(
            const ::std::vector<int32_t>& pids,
            ::std::vector<int32_t>* states,
            ::std::vector<int32_t>* scores) override {
        states->assign(pids.size(), 0);
        scores->assign(pids.size(), 0);
        return ::android::binder::Status::ok();
    }
};

"""
        text = text[:block_start] + replacement + text[block_end:]
    elif "#include <android/os/BnProcessInfoService.h>" not in text:
        raise SystemExit(f"processinfo block not found in {services_h}")
    services_h.write_text(text, encoding="utf-8")
    print(f"patched {services_h}")

    android_mk = root / "external/droidmedia/Android.mk"
    mk = android_mk.read_text(encoding="utf-8")
    for module in ("minimediaservice", "minisfservice", "libminisf"):
        marker = f"LOCAL_MODULE := {module}\n"
        snippet = (
            "ifeq ($(shell test $(ANDROID_MAJOR) -ge 16 && echo true),true)\n"
            "LOCAL_STATIC_LIBRARIES += process_info_service_aidl-cpp\n"
            "endif\n"
        )
        if marker not in mk:
            raise SystemExit(f"module marker not found in {android_mk}: {module}")
        full = snippet + marker
        if full not in mk:
            idx = mk.index(marker)
            mk = mk[:idx] + snippet + mk[idx:]
    android_mk.write_text(mk, encoding="utf-8")
    print(f"patched {android_mk}")


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")

    replace_exact(
        root / "external/droidmedia/Android.mk",
        """ANDROID_MAJOR = $(shell echo $(PLATFORM_VERSION) | cut -d . -f 1)
ANDROID_MINOR = $(shell echo $(PLATFORM_VERSION) | cut -d . -f 2)
ANDROID_MICRO = $(shell echo $(PLATFORM_VERSION) | cut -d . -f 3)
""",
        """# Android 16 reports PLATFORM_VERSION=Baklava; the checks below need numbers.
DROIDMEDIA_PLATFORM_VERSION := $(PLATFORM_VERSION)
ifeq ($(DROIDMEDIA_PLATFORM_VERSION),Baklava)
DROIDMEDIA_PLATFORM_VERSION := 16.0.0
endif
ANDROID_MAJOR = $(shell echo $(DROIDMEDIA_PLATFORM_VERSION) | cut -d . -f 1)
ANDROID_MINOR = $(shell echo $(DROIDMEDIA_PLATFORM_VERSION) | cut -d . -f 2)
ANDROID_MICRO = $(shell echo $(DROIDMEDIA_PLATFORM_VERSION) | cut -d . -f 3)
""",
    )
    replace_exact(
        root / "external/droidmedia/Android.mk",
        """ifeq ($(shell test $(ANDROID_MAJOR) -ge 16 && echo true),true)
LOCAL_SHARED_LIBRARIES += libtinyxml2
endif
""",
        """ifeq ($(shell test $(ANDROID_MAJOR) -ge 16 && echo true),true)
LOCAL_SHARED_LIBRARIES += libtinyxml2 \\
                          libcameracompatbilityinfo
endif
""",
    )

    camera_cpp = root / "external/droidmedia/droidmediacamera.cpp"
    replace_exact(
        camera_cpp,
        """#if ANDROID_MAJOR >= 15
#include <android/content/AttributionSourceState.h>
#endif
""",
        """#if ANDROID_MAJOR >= 15
#include <android/content/AttributionSourceState.h>
#endif
#if ANDROID_MAJOR >= 16
#include <android/content/res/CameraCompatibilityInfo.h>
#endif
""",
    )
    replace_exact(
        camera_cpp,
        """    if (android::Camera::getCameraInfo(camera_number,
#if ANDROID_MAJOR >= 13 && (!defined(LEGACY_ANDROID_13_REVISION) || LEGACY_ANDROID_13_REVISION >= 32)
                                       false/*overrideToPortrait*/,
#endif
""",
        """    if (android::Camera::getCameraInfo(camera_number,
#if ANDROID_MAJOR >= 16
                                       android::content::res::CameraCompatibilityInfo(),
#elif ANDROID_MAJOR >= 13 && (!defined(LEGACY_ANDROID_13_REVISION) || LEGACY_ANDROID_13_REVISION >= 32)
                                       false/*overrideToPortrait*/,
#endif
""",
    )
    replace_exact(
        camera_cpp,
        """    cam->m_camera = android::Camera::connect(camera_number
\t\t\t\t\t     , __ANDROID_API_FUTURE__
\t\t\t\t\t     , false
\t\t\t\t\t     , false
\t\t\t\t\t     , clientAttribution
\t\t\t\t\t     , 0
\t\t\t\t\t     );
""",
        """    cam->m_camera = android::Camera::connect(camera_number
\t\t\t\t\t     , __ANDROID_API_FUTURE__
#if ANDROID_MAJOR >= 16
\t\t\t\t\t     , android::content::res::CameraCompatibilityInfo()
#else
\t\t\t\t\t     , false
#endif
\t\t\t\t\t     , false
\t\t\t\t\t     , clientAttribution
\t\t\t\t\t     , 0
\t\t\t\t\t     );
""",
    )

    patch_droidmedia_services(root)

    hybris_boot = root / "hybris/hybris-boot/Android.mk"
    replace_exact(
        hybris_boot,
        """ANDROID_VERSION_MAJOR := $(word 1, $(subst ., , $(PLATFORM_VERSION)))
ANDROID_VERSION_MINOR := $(word 2, $(subst ., , $(PLATFORM_VERSION)))
""",
        """# Android 16 reports PLATFORM_VERSION=Baklava; the checks below need numbers.
HYBRIS_PLATFORM_VERSION := $(PLATFORM_VERSION)
ifeq ($(HYBRIS_PLATFORM_VERSION),Baklava)
HYBRIS_PLATFORM_VERSION := 16.0
endif
ANDROID_VERSION_MAJOR := $(word 1, $(subst ., , $(HYBRIS_PLATFORM_VERSION)))
ANDROID_VERSION_MINOR := $(word 2, $(subst ., , $(HYBRIS_PLATFORM_VERSION)))
""",
    )
    replace_exact(
        hybris_boot,
        "audioflingerglue: $(shell external/audioflingerglue/detect_build_targets.sh $(PORT_ARCH) $(TARGET_ARCH))\n",
        """ifneq (,$(wildcard external/audioflingerglue/detect_build_targets.sh))
audioflingerglue: $(shell external/audioflingerglue/detect_build_targets.sh $(PORT_ARCH) $(TARGET_ARCH))
endif
""",
    )
    # Android 16 doesn't build a host xmllint into out/ for this target graph;
    # use the installed xmllint from PATH so battery capacity is still read.
    replace_exact(
        hybris_boot,
        """ifeq ($(strip $(PROVIDE_POWER_PROFILE)),1)
ifndef XMLLINT
XMLLINT := xmllint
endif
""",
        """ifeq ($(strip $(PROVIDE_POWER_PROFILE)),1)
ifeq ($(wildcard $(XMLLINT)),)
XMLLINT := $(shell command -v xmllint 2>/dev/null || echo xmllint)
endif
""",
    )


if __name__ == "__main__":
    main()

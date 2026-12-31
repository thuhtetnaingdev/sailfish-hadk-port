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
    replace_exact(
        services_h,
        """    virtual status_t logFgsApiStateChanged(int32_t apiType, int32_t state, int32_t appUid,
                                           int32_t appPid) {
        return BAD_VALUE;
    };
};
""",
        """    virtual status_t logFgsApiStateChanged(int32_t apiType, int32_t state, int32_t appUid,
                                           int32_t appPid) {
        return BAD_VALUE;
    };

    virtual status_t registerProcessObserver(const sp<android::app::IProcessObserver>&) override {
        return NO_ERROR;
    }

    virtual status_t unregisterProcessObserver(const sp<android::app::IProcessObserver>&) override {
        return NO_ERROR;
    }

    virtual status_t getRunningAppProcesses(std::vector<android::app::RunningAppProcessInfo>*) override {
        return NO_ERROR;
    }
};
""",
    )
    replace_exact(
        services_h,
        """    binder::Status getStagedApexInfos(::std::vector<content::pm::StagedApexInfo>* _aidl_return) override {
        return binder::Status::ok();
    }
};
""",
        """    binder::Status getStagedApexInfos(::std::vector<content::pm::StagedApexInfo>* _aidl_return) override {
        return binder::Status::ok();
    }

    binder::Status getPackageInfoWithSigningInfo(
            const String16&, int32_t,
            ::std::optional<content::pm::PackageInfoNative>* _aidl_return) override {
        _aidl_return->reset();
        return binder::Status::ok();
    }

    binder::Status getPackageInfoWithSigningInfoForUid(
            int32_t,
            ::std::optional<::std::vector<::std::optional<content::pm::PackageInfoNative>>>* _aidl_return) override {
        _aidl_return->reset();
        return binder::Status::ok();
    }

    binder::Status checkPermission(const String16&, const String16&, int32_t,
                                   int32_t* _aidl_return) override {
        *_aidl_return = 0;
        return binder::Status::ok();
    }
};
""",
    )

    audio_h = root / "external/droidmedia/services/audiopolicy/audiopolicy_16_0_0.h"
    replace_exact(
        audio_h,
        """    ::binder::Status startOutput(int32_t portId) override {
        return ::binder::Status::ok();
    }
""",
        """    ::binder::Status startOutput(int32_t portId,
                                 media::StartOutputResponse* _aidl_return) override {
        _aidl_return->volume = 1.0f;
        _aidl_return->muted = false;
        return ::binder::Status::ok();
    }
""",
    )
    replace_exact(
        audio_h,
        """    ::binder::Status releaseOutput(int32_t portId) override {
        return ::binder::Status::ok();
    }
""",
        """    ::binder::Status releaseOutput(int32_t portId) override {
        return ::binder::Status::ok();
    }
    ::binder::Status forceReleaseDirectOutput(int32_t output) override {
        return ::binder::Status::ok();
    }
""",
    )
    replace_exact(
        audio_h,
        """    ::binder::Status getMaxVolumeIndexForAttributes(const media::audio::common::AudioAttributes &,
                                                    int32_t *index) override {
        return ::binder::Status::ok();
    }

    ::binder::Status getStrategyForStream""",
        """    ::binder::Status getMaxVolumeIndexForAttributes(const media::audio::common::AudioAttributes &,
                                                    int32_t *index) override {
        return ::binder::Status::ok();
    }

    ::binder::Status setVolumeIndexForGroup(
            int32_t, const media::audio::common::AudioDeviceDescription&,
            int32_t, bool) override {
        return ::binder::Status::ok();
    }
    ::binder::Status getVolumeIndexForGroup(
            int32_t, const media::audio::common::AudioDeviceDescription&,
            int32_t* _aidl_return) override {
        *_aidl_return = 0;
        return ::binder::Status::ok();
    }
    ::binder::Status getMaxVolumeIndexForGroup(int32_t, int32_t* _aidl_return) override {
        *_aidl_return = 0;
        return ::binder::Status::ok();
    }
    ::binder::Status getMinVolumeIndexForGroup(int32_t, int32_t* _aidl_return) override {
        *_aidl_return = 0;
        return ::binder::Status::ok();
    }
    ::binder::Status setMaxVolumeIndexForGroup(int32_t, int32_t) override {
        return ::binder::Status::ok();
    }
    ::binder::Status setMinVolumeIndexForGroup(int32_t, int32_t) override {
        return ::binder::Status::ok();
    }

    ::binder::Status getStrategyForStream""",
    )
    replace_exact(
        audio_h,
        """    ::binder::Status setEnableHardening(bool) {
        return ::binder::Status::ok();
    }
""",
        """    ::binder::Status getAttributesForStreamType(
            media::audio::common::AudioStreamType,
            media::audio::common::AudioAttributes* _aidl_return) override {
        return ::binder::Status::ok();
    }
    ::binder::Status getStreamTypeForAttributes(
            const media::audio::common::AudioAttributes&,
            media::audio::common::AudioStreamType* _aidl_return) override {
        *_aidl_return = static_cast<media::audio::common::AudioStreamType>(-1);
        return ::binder::Status::ok();
    }
    ::binder::Status setEnableHardening(bool) {
        return ::binder::Status::ok();
    }
""",
    )

    android_mk.write_text(mk, encoding="utf-8")
    print(f"patched {android_mk}")


def patch_art_hybris_tls(root: Path) -> None:
    """ART's Bionic fast TLS slot is disabled by the hybris bionic patch.

    The HADK bionic TLS patch intentionally leaves TLS_SLOT_ART_THREAD_SELF
    empty to free the slot for libhybris, so ART must use its portable
    pthread_key path on Bionic too.
    """
    thread_current = root / "art/runtime/thread-current-inl.h"
    replace_exact(
        thread_current,
        """#ifdef __BIONIC__
    void* thread = __get_tls()[TLS_SLOT_ART_THREAD_SELF];
#else
    Thread* thread = Thread::self_tls_;
#endif
""",
        """    void* thread = pthread_getspecific(Thread::pthread_key_self_);
""",
    )

    thread_cc = root / "art/runtime/thread.cc"
    replace_exact(
        thread_cc,
        """#ifdef __BIONIC__
  __get_tls()[TLS_SLOT_ART_THREAD_SELF] = this;
#else
  CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, this), "attach self");
  Thread::self_tls_ = this;
#endif
""",
        """  CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, this), "attach self");
#ifndef __BIONIC__
  Thread::self_tls_ = this;
#endif
""",
    )
    replace_exact(
        thread_cc,
        """#ifdef __BIONIC__
    __get_tls()[TLS_SLOT_ART_THREAD_SELF] = self;
#else
    CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, self), "reattach self");
    Thread::self_tls_ = self;
#endif
""",
        """    CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, self), "reattach self");
#ifndef __BIONIC__
    Thread::self_tls_ = self;
#endif
""",
    )

    thread_list = root / "art/runtime/thread_list.cc"
    replace_exact(
        thread_list,
        """#ifdef __BIONIC__
  __get_tls()[TLS_SLOT_ART_THREAD_SELF] = nullptr;
#else
  CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, nullptr), "detach self");
  Thread::self_tls_ = nullptr;
#endif
""",
        """  CHECK_PTHREAD_CALL(pthread_setspecific, (Thread::pthread_key_self_, nullptr), "detach self");
#ifndef __BIONIC__
  Thread::self_tls_ = nullptr;
#endif
""",
    )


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
                          libcameracompatbilityinfo \\
                          com.android.window.flags.window-aconfig_flags_c_lib
endif
""",
    )
    replace_exact(
        root / "external/droidmedia/Android.mk",
        """ifeq ($(shell test $(ANDROID_MAJOR) -ge 15 && echo true),true)
LOCAL_SHARED_LIBRARIES += framework-permission-aidl-cpp
endif
""",
        """ifeq ($(shell test $(ANDROID_MAJOR) -ge 15 && echo true),true)
LOCAL_SHARED_LIBRARIES += framework-permission-aidl-cpp
endif

ifeq ($(shell test $(ANDROID_MAJOR) -ge 16 && echo true),true)
LOCAL_SHARED_LIBRARIES += libcameracompatbilityinfo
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
    patch_art_hybris_tls(root)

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
    # use a private xmllint lookup so battery capacity is still read without
    # breaking the global XMLLINT used by product copy-xml rules.
    replace_exact(
        hybris_boot,
        """ifeq ($(strip $(PROVIDE_POWER_PROFILE)),1)
ifndef XMLLINT
XMLLINT := xmllint
endif

BATTERY_CAPACITY := $(shell $(XMLLINT) --xpath 'string(/device[@name="Android"]/item[@name="battery.capacity"])' $(POWER_PROFILE))
""",
        """ifeq ($(strip $(PROVIDE_POWER_PROFILE)),1)
HYBRIS_XMLLINT := $(firstword $(wildcard /usr/bin/xmllint /bin/xmllint))
ifeq ($(strip $(HYBRIS_XMLLINT)),)
HYBRIS_XMLLINT := xmllint
endif

BATTERY_CAPACITY := $(shell $(HYBRIS_XMLLINT) --xpath 'string(/device[@name="Android"]/item[@name="battery.capacity"])' $(POWER_PROFILE))
""",
    )


if __name__ == "__main__":
    main()

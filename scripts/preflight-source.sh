#!/usr/bin/env bash
# Fail fast after sync if a required project/file was skipped by repo groups.
set -euo pipefail
: "${SRC:?}"
cd "$SRC"

failed=0
check_path() {
  if [[ ! -e $1 ]]; then
    echo "::error::Missing required source path: $1"
    failed=1
  fi
}
check_nonempty_dir() {
  if [[ ! -d $1 ]] || ! find "$1" -type f -print -quit | grep -q .; then
    echo "::error::Missing or empty required source directory: $1"
    failed=1
  fi
}

check_path prebuilts/abi-dumps/ndk/21/arm64/libEGL/abi.stg
check_path prebuilts/abi-dumps/ndk/21/arm64/libGLESv2/abi.stg
check_nonempty_dir prebuilts/abi-dumps/platform
check_nonempty_dir prebuilts/abi-dumps/vndk
check_path external/libhybris/compat/hwc2/Android.mk
check_path hardware/qcom-caf/common/common.mk
check_path device/nothing/frogger/BoardConfig.mk
check_path vendor/nothing/frogger/frogger-vendor.mk
check_path build/soong/soong_ui.bash
check_path build/make/core/main.mk
check_path prebuilts/go/linux-x86/bin/go
check_path prebuilts/build-tools/linux-x86/bin
if [[ ! -x /usr/bin/xmllint && ! -x /bin/xmllint ]]; then
  echo "::error::xmllint is not installed in /usr/bin or /bin"
  failed=1
fi

if (( failed )); then
  exit 1
fi
echo "Preflight source checks passed"

#!/usr/bin/env bash
# Build only the stock frogger kernel in CI. No hybris-boot until mountpoints exist.
set -euo pipefail
: "${SRC:?}" "${JOB_START:?}"

if [[ ${GITHUB_ACTIONS:-false} != true ]]; then
  echo "This build script only runs on GitHub Actions" >&2
  exit 1
fi

cd "$SRC"
mkdir -p /build/evidence
export OUT_DIR=out
export USE_CCACHE=1
export CCACHE_EXEC=/usr/bin/ccache
export ALLOW_MISSING_DEPENDENCIES=true
export SKIP_ABI_CHECKS=true

elapsed=$(( ($(date +%s) - JOB_START) / 60 ))
minutes=$(( ${JOB_BUDGET_MIN:-350} - elapsed - ${PACK_RESERVE_MIN:-45} ))
if (( minutes < 10 )); then
  echo "::error::Only ${minutes} min left for the kernel build after ${elapsed} min of setup"
  exit 1
fi
echo "Building for up to $minutes min after ${elapsed} min of setup"

set +e
timeout -s INT -k 10m "${minutes}m" \
  bash --noprofile --norc -c '
    set -eo pipefail
    cd "$1"
    set +u
    source build/envsetup.sh >/dev/null
    lunch lineage_frogger trunk_staging userdebug
    {
      echo "DEVICE=$DEVICE"
      echo "TARGET_PRODUCT=$TARGET_PRODUCT"
      echo "TARGET_BUILD_VARIANT=$TARGET_BUILD_VARIANT"
      echo "TARGET_ARCH=$TARGET_ARCH"
      echo "OUT_DIR=$OUT_DIR"
    } > /build/evidence/build-env.txt
    m -j"$2" kernel
  ' _ "$SRC" "${BUILD_JOBS:-4}" 2>&1 | tee /build/evidence/kernel-build.log
rc=${PIPESTATUS[0]}
set -e
echo "$rc" > /build/evidence/kernel-build.exitcode
exit "$rc"

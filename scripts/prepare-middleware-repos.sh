#!/usr/bin/env bash
# Ensure middleware source checkouts have the tags/packaging expected by
# rpm/dhd/helpers/build_packages.sh before the Stage 2 package build.
set -euo pipefail
: "${SRC:?}"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$SRC"

if [[ -d external/droidmedia ]]; then
  if ! git -C external/droidmedia describe --tags >/dev/null 2>&1; then
    echo "Fetching droidmedia tags"
    git -C external/droidmedia fetch --tags --force \
      https://github.com/sailfishos/droidmedia || true
  fi
  if ! git -C external/droidmedia describe --tags >/dev/null 2>&1; then
    tag="0.$(git -C external/droidmedia show -s --format=%cd --date=format:%Y%m%d HEAD).0"
    echo "Tagging droidmedia HEAD as $tag"
    git -C external/droidmedia tag -f "$tag" HEAD
  fi
fi

if [[ -d external/libhybris ]]; then
  echo "Installing in-place libhybris RPM packaging spec"
  mkdir -p external/libhybris/rpm
  cp "$HERE/hybris/libhybris-rpm/libhybris.spec" \
    external/libhybris/rpm/libhybris.spec
  if ! git -C external/libhybris describe --tags >/dev/null 2>&1; then
    # The sailfishos-mirror/libhybris checkout does not carry tags and its
    # current HEAD is newer than the last mer-hybris tag (0.0.5.58).
    echo "Tagging libhybris HEAD as 0.0.5.59"
    git -C external/libhybris tag -f 0.0.5.59 HEAD
  fi
  echo "libhybris version: $(git -C external/libhybris describe --tags)"
fi

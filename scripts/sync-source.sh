#!/usr/bin/env bash
# Shallow-sync mer-hybris HADK and the pinned frogger projects into $SRC.
set -euo pipefail
: "${SRC:?}" "${HADK_BRANCH:?}"

if [[ ${GITHUB_ACTIONS:-false} != true ]]; then
  echo "This sync script only runs on GitHub Actions" >&2
  exit 1
fi

STATE_DIR=${STATE_DIR:-/build/state}
pinned=$STATE_DIR/pinned.xml
EVIDENCE=${EVIDENCE:-/build/evidence}
mkdir -p "$SRC" "$STATE_DIR" "$EVIDENCE"
cd "$SRC"

repo init -u https://github.com/mer-hybris/android.git -b "$HADK_BRANCH" \
  --git-lfs --depth=1 --no-clone-bundle -g default,pdk,qcom,-darwin,-mips,-notdefault,-cts

args=(-c --no-tags --no-clone-bundle --optimized-fetch --force-sync -j"${SYNC_JOBS:-8}")
if [[ -f $pinned && ${USE_PINNED_MANIFEST:-0} == 1 ]]; then
  rm -rf .repo/local_manifests
  cp "$pinned" .repo/manifests/pinned.xml
  args+=(-m pinned.xml)
else
  mkdir -p .repo/local_manifests
  cp "$GITHUB_WORKSPACE/port-repo/local_manifests/frogger.xml" .repo/local_manifests/frogger.xml
fi

repo sync "${args[@]}" || { echo "Sync failed, retrying gently"; repo sync "${args[@]}" -j4; }

if [[ ! -f $pinned ]]; then
  repo manifest -r -o "$pinned"
fi
cp .repo/local_manifests/frogger.xml "$EVIDENCE/frogger.xml" 2>/dev/null || cp "$pinned" "$EVIDENCE/frogger.xml"

df -h "$(dirname "$SRC")" | tee "$EVIDENCE/disk-after-sync.txt"
du -sh . 2>/dev/null | tee "$EVIDENCE/source-size.txt" || true

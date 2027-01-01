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
  --git-lfs --depth=1 --no-clone-bundle -g default,pdk,qcom,-darwin,-mips,-notdefault

args=(-c --no-tags --no-clone-bundle --optimized-fetch --force-sync -j"${SYNC_JOBS:-8}")
if [[ -f $pinned && ${USE_PINNED_MANIFEST:-0} == 1 ]]; then
  rm -rf .repo/local_manifests
  # Resume states created before the ABI dumps were restored may not list
  # them, or list them under groups excluded by our sync group filter.
  python3 - "$pinned" <<'PY'
import re
import sys
from pathlib import Path
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
projects = [
    ("platform/prebuilts/abi-dumps/ndk", "prebuilts/abi-dumps/ndk",
     "77d8fe1a11366ff90851d17cd2df48db8b6c8693"),
    ("platform/prebuilts/abi-dumps/platform", "prebuilts/abi-dumps/platform",
     "8097bb8a8eb03da64b6e35c5da0f1163accbd063"),
    ("platform/prebuilts/abi-dumps/vndk", "prebuilts/abi-dumps/vndk",
     "717d6ca4f41dde94993cf086991988f4686caa34"),
]
changed = False
for name, tree, revision in projects:
    pattern = re.compile(
        rf'^  <project\b[^>]*name="{re.escape(name)}"[^>]*/>$', re.MULTILINE
    )
    match = pattern.search(text)
    if match:
        line = match.group(0)
        if 'groups="default"' in line:
            continue
        if 'groups="' in line:
            newline = re.sub(r'groups="[^"]*"', 'groups="default"', line)
        else:
            newline = line[:-2] + ' groups="default"/>'
    else:
        newline = (
            f'  <project name="{name}" path="{tree}" remote="aosp" '
            f'revision="{revision}" upstream="refs/tags/android-16.0.0_r4" '
            f'dest-branch="refs/tags/android-16.0.0_r4" '
            f'groups="default" clone-depth="1"/>'
        )
        if "</manifest>" not in text:
            raise SystemExit(f"manifest end not found in {path}")
        text = text.replace("</manifest>", newline + "\n</manifest>", 1)
        changed = True
        continue
    text = text[:match.start()] + newline + text[match.end():]
    changed = True
if changed:
    path.write_text(text, encoding="utf-8")
    print(f"forced ABI dump projects into default sync group in {path}")
PY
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

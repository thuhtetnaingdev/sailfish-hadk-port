#!/usr/bin/env bash
# Apply the small build fixes from justjoshin78/frogger-lineage.
# Usage: ./apply-frogger-patches.sh /path/to/android-tree
set -euo pipefail
TOP="$(cd "${1:?usage: $0 /path/to/android-tree}" && pwd)"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
for patch in "$HERE"/patches/*.patch; do
    name="$(basename "$patch" .patch)"
    case "$name" in
        external_*)        path="external/${name#external_}" ;;
        hardware_qcom-caf_*)
            rest="${name#hardware_qcom-caf_}"
            path="hardware/qcom-caf/${rest%%_*}/${rest#*_}"
            [ "$rest" = common ] && path="hardware/qcom-caf/common"
            ;;
        *) echo "Unknown patch name: $name" >&2; exit 1 ;;
    esac
    if git -C "$TOP/$path" apply --reverse --check "$patch" 2>/dev/null; then
        echo "already applied: $path"
    else
        git -C "$TOP/$path" apply "$patch"
        echo "applied:         $path"
    fi
done

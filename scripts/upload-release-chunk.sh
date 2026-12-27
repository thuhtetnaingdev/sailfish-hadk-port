#!/usr/bin/env bash
# Upload one chunk from stdin to a release, then delete the temporary file.
set -euo pipefail
release_tag=$1
chunk_name=$2

tmp_dir=$(mktemp -d)
trap 'rm -rf "$tmp_dir"' EXIT
file="$tmp_dir/$chunk_name"
cat > "$file"

for try in 1 2 3; do
  if gh release upload "$release_tag" "$file" --clobber; then
    echo "uploaded $chunk_name ($(du -h "$file" | cut -f1))"
    exit 0
  fi
  (( try == 3 )) && { echo "::error::Upload of $chunk_name failed"; exit 1; }
  sleep $(( try * 20 ))
done

#!/usr/bin/env bash
# Pass build state between relay stages through a temporary GitHub prerelease.
set -euo pipefail

STATE_DIR=/build/state
CHUNK=${CHUNK:-1900M}
mkdir -p "$STATE_DIR"

case ${1:?usage: state.sh meta|restore|save|next} in
meta)
  if [[ -z ${STATE_TAG:-} ]]; then
    {
      echo "BUILD_DATETIME=$(date +%s)"
      echo "BUILD_NUMBER=eng.$(date -u +%Y%m%d.%H%M%S)"
    } > "$STATE_DIR/state.env"
  else
    gh release download "$STATE_TAG" -p pinned.xml -p state.env -D "$STATE_DIR" --clobber
  fi
  cat "$STATE_DIR/state.env" >> "$GITHUB_ENV"
  cat "$STATE_DIR/state.env"
  ;;

restore)
  : "${STATE_TAG:?}"
  mapfile -t parts < <(gh release view "$STATE_TAG" --json assets -q '.assets[].name' \
                        | grep '^out\.tar\.zst\.' | sort)
  (( ${#parts[@]} )) || { echo "::error::No out/ chunks in release $STATE_TAG"; exit 1; }
  echo "Restoring out/ from ${#parts[@]} chunks"
  restore_out() {
    local part
    for part in "${parts[@]}"; do
      gh release download "$STATE_TAG" -p "$part" -O - || return 1
    done
  }
  attempt=1
  while (( attempt <= 3 )); do
    rm -rf "$(dirname "${OUT_DIR:?}")/out"
    if restore_out | zstd -d -T0 | tar -x -C "$(dirname "${OUT_DIR:?}")"; then
      break
    fi
    echo "Restore attempt $attempt failed" >&2
    if (( attempt == 3 )); then
      echo "::error::Could not restore out/ from $STATE_TAG"
      exit 1
    fi
    sleep 15
    attempt=$((attempt + 1))
  done
  du -sh "${OUT_DIR:?}" || true
  ;;

save)
  : "${OUT_DIR:?}" "${DEVICE:?}" "${STAGE:?}"
  tag="state-${DEVICE}-${GITHUB_RUN_ID}"
  gh release create "$tag" --prerelease --target "$GITHUB_SHA" \
    --title "Temporary build state: $DEVICE stage $STAGE" \
    --notes "Intermediate CI build state. The next stage deletes it automatically."
  gh release upload "$tag" "$STATE_DIR/pinned.xml" "$STATE_DIR/state.env"

  export tag STATE_DIR
  chunk_dir="$STATE_DIR/chunks-${GITHUB_RUN_ID:-$$}"
  rm -rf "$chunk_dir"
  mkdir -p "$chunk_dir"
  # --format=posix keeps nanosecond mtimes, which ninja's up-to-date checks rely on.
  tar --format=posix -C "$(dirname "$OUT_DIR")" -cf - "$(basename "$OUT_DIR")" \
    | zstd -T0 -3 \
    | split -b "$CHUNK" -d -a 3 - "$chunk_dir/out.tar.zst."
  find "$chunk_dir" -type f -name 'out.tar.zst.*' -print0 \
    | sort -z \
    | xargs -0 -n1 -P "${UPLOAD_JOBS:-4}" bash -c '
        file=$1
        for try in 1 2 3; do
          if gh release upload "$tag" "$file" --clobber; then
            echo "uploaded $(basename "$file") ($(du -h "$file" | cut -f1))"
            rm -f "$file"
            exit 0
          fi
          echo "Upload of $(basename "$file") failed (attempt $try)" >&2
          sleep $((try * 20))
        done
        exit 1
      ' _
  rm -rf "$chunk_dir"
  echo "NEW_STATE_TAG=$tag" >> "$GITHUB_ENV"
  ;;

_chunk)
  file="$STATE_DIR/$2"
  cat > "$file"
  for try in 1 2 3; do
    if gh release upload "$tag" "$file" --clobber; then break; fi
    (( try == 3 )) && { echo "::error::Upload of $2 failed"; exit 1; }
    sleep $(( try * 20 ))
  done
  echo "uploaded $2 ($(du -h "$file" | cut -f1))"
  rm -f "$file"
  ;;

next)
  NEW_STATE_TAG=${NEW_STATE_TAG:-state-${DEVICE:?}-${GITHUB_RUN_ID:?}}
  gh workflow run stage1-hybris-hal.yml --ref "$GITHUB_REF_NAME" \
    -f max_stages="$MAX_STAGES" -f stage="$(( STAGE + 1 ))" -f state_tag="$NEW_STATE_TAG"
  echo "Queued stage $(( STAGE + 1 ))"
  ;;

*) echo "unknown command $1"; exit 2 ;;
esac

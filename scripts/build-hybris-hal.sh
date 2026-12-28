#!/usr/bin/env bash
# Build hybris-hal for frogger until the job budget runs out, then let the relay resume.
set -euo pipefail
: "${SRC:?}" "${OUT_DIR:?}" "${JOB_START:?}"

if [[ ${GITHUB_ACTIONS:-false} != true ]]; then
  echo "This build script only runs on GitHub Actions" >&2
  exit 1
fi

cd "$SRC"
mkdir -p /build/evidence

elapsed=$(( ($(date +%s) - JOB_START) / 60 ))
minutes=$(( ${JOB_BUDGET_MIN:-350} - elapsed - ${PACK_RESERVE_MIN:-50} ))
if (( minutes < 20 )); then
  echo "::error::Only ${minutes} min left after ${elapsed} min of setup"
  exit 1
fi
echo "Building for up to $minutes min after ${elapsed} min of setup"

monitor() {
  while sleep 600; do
    echo "[monitor] $(df -h /build | tail -1) | $(free -g | awk '/Mem/{print "ram "$3"G"} /Swap/{print "swap "$3"G"}' | tr '\n' ' ')"
  done
}
monitor &
monitor_pid=$!
trap 'kill "$monitor_pid" 2>/dev/null || true' EXIT

for pid in $(pgrep -f 'Runner.(Listener|Worker)|actions-runner|provjobd' || true); do
  echo -1000 | sudo tee "/proc/$pid/oom_score_adj" >/dev/null || true
done

run_m() {
  local targets=$1
  local left=$(( (deadline - $(date +%s)) / 60 ))
  (( left > 0 )) || return 124
  sudo -E systemd-run --quiet --scope --uid="$(id -u)" --gid="$(id -g)" \
    -p MemoryHigh="${BUILD_MEM_HIGH:-12G}" -p MemorySwapMax=infinity \
    env PATH="$PATH" HOME="$HOME" USER="$(id -un)" \
    timeout -s INT -k 10m "${left}m" nice -n 19 ionice -c 3 env OUT_DIR=out bash -c '
      set -eo pipefail
      cd "$1"
      set +u
      source build/envsetup.sh >/dev/null
      selected=
      for rel in trunk_staging bp4a; do
        echo "Trying lunch lineage_frogger $rel userdebug"
        if lunch lineage_frogger "$rel" userdebug && [[ ${TARGET_PRODUCT:-} == lineage_frogger ]]; then
          selected=$rel
          break
        fi
      done
      if [[ -z $selected ]]; then
        echo "::error::Could not select the lineage_frogger product"
        for rel in trunk_staging bp4a; do
          echo "--- soong trace $rel ---"
          ( set -x
            TARGET_PRODUCT=lineage_frogger TARGET_RELEASE="$rel" \
              TARGET_BUILD_VARIANT=userdebug \
              bash -x build/soong/soong_ui.bash --dumpvar-mode TARGET_PRODUCT
          ) 2>&1 | tail -200 || true
        done
        echo "--- prebuilt go ---"
        prebuilts/go/linux-x86/bin/go version 2>&1 || true
        ls -l prebuilts/go/linux-x86/bin/go prebuilts/build-tools/linux-x86/bin 2>&1 | head -10
        echo "--- soong logs ---"
        ls -l out/soong.log out/error.log out/soong_ui 2>&1 || true
        tail -80 out/soong.log 2>/dev/null || true
        ls -l device/nothing/frogger/AndroidProducts.mk \
              device/nothing/frogger/lineage_frogger.mk \
              vendor/nothing/frogger/frogger-vendor.mk \
              hardware/qcom-caf/common/common.mk \
              build/soong/soong_ui.bash \
              build/release/release_config_map.mk 2>&1 || true
        exit 1
      fi
      echo "Selected lineage_frogger $selected userdebug"
      m -j"$3" $2
    ' _ "$SRC" "$targets" "${BUILD_JOBS:-4}" 2>&1 | tee -a /build/evidence/hybris-hal.log
}

deadline=$(( $(date +%s) + minutes * 60 ))

# Test suites are excluded from the sync, so some host test-helper modules are
# left pointing at modules that do not exist. Soong names every offender in
# its build-graph check; patch them out one batch at a time until the graph is
# clean. The build itself only starts after this loop succeeds.
attempt=1
max_attempts=${SOONG_PRUNE_ATTEMPTS:-30}
while true; do
  log_start=$(( $(wc -l < /build/evidence/hybris-hal.log 2>/dev/null || echo 0) + 1 ))
  set +e
  run_m nothing
  rc=$?
  set -e
  (( rc == 0 )) && break
  if (( attempt >= max_attempts )); then
    echo "::error::Soong build graph still failing after $attempt attempt(s)"
    break
  fi
  tail -n +"$log_start" /build/evidence/hybris-hal.log > /tmp/soong-attempt.log
  set +e
  python3 "$GITHUB_WORKSPACE/port-repo/scripts/prune-undefined-modules.py" "$SRC" /tmp/soong-attempt.log
  prune_rc=$?
  set -e
  if (( prune_rc != 0 )); then
    echo "::error::Build failed with errors that automatic module pruning cannot fix (prune rc=$prune_rc)"
    break
  fi
  attempt=$(( attempt + 1 ))
  echo "Retrying Soong graph check after pruning (attempt $attempt/$max_attempts)"
done

if (( rc == 0 )); then
  set +e
  run_m "hybris-hal droidmedia"
  rc=$?
  set -e
fi

# Stage 2 needs complete Android system/vendor trees, not only the boot images.
if (( rc == 0 )); then
  set +e
  run_m "systemimage vendorimage productimage systemextimage odmimage vendor_dlkmimage system_dlkmimage"
  rc=$?
  set -e
fi

case $rc in
  0)
    echo "result=done" >> "$GITHUB_OUTPUT"
    echo "hybris-hal and Android partition images finished"
    ;;
  124|130|137|143)
    echo "result=timeout" >> "$GITHUB_OUTPUT"
    echo "Time budget used up; handing off to the next stage"
    ;;
  *)
    echo "::error::hybris-hal failed (exit $rc)"
    exit "$rc"
    ;;
esac

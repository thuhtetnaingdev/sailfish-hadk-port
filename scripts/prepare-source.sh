#!/usr/bin/env bash
# Apply HADK and frogger patches, then collect device-specific evidence.
set -euo pipefail
: "${SRC:?}"

cd "$SRC"
mkdir -p /build/evidence/device

for required in \
  hardware/qcom-caf/common/common.mk \
  vendor/nothing/frogger/frogger-vendor.mk \
  vendor/lineage/config/common_full_phone.mk \
  device/nothing/frogger/AndroidProducts.mk \
  build/release/release_config_map.mk \
  build/release/release_configs/bp4a.textproto \
  build/soong/soong_ui.bash \
  build/blueprint/Android.bp \
  external/skia/Android.bp \
  prebuilts/go/linux-x86/bin/go \
  prebuilts/build-tools/linux-x86/bin; do
  [[ -e $required ]] || { echo "::error::Missing required frogger project path: $required"; exit 1; }
done

echo "=== Apply mer-hybris hybris-23.2 patches ==="
bash hybris-patches/apply-patches.sh
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-vendorimage-build.py" "$SRC"

echo "=== Apply verified frogger build fixes ==="
bash "$GITHUB_WORKSPACE/port-repo/apply-frogger-patches.sh" "$SRC"

python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-libhybris-android16.py" "$SRC"
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-hybris-android16.py" "$SRC"
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-qcom-sepolicy.py" "$SRC"

python3 "$GITHUB_WORKSPACE/port-repo/scripts/enable-sdk-api-scopes.py" "$SRC/build/soong/java/sdk_library.go"

# The generic Trusty QEMU reference target needs the 12 GB android-emulator
# prebuilt repository for files it packages. It is not part of frogger, so drop
# that target tree and the disabled Trusty TEE packaging genrule instead of
# syncing the emulator repository for unused files. Keep trusty/vendor/google/aosp:
# its script modules define the unsigned Trusty test VM images used by Virtualization.
rm -rf device/generic/trusty
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-trusty-scripts.py" "$SRC"
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-art-run-tests.py" "$SRC"
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-build-manifest.py" "$SRC"

echo "=== Allow libhybris Android.mk files in Soong ==="
python3 - <<'PYALLOW'
from pathlib import Path
p = Path("build/soong/ui/build/androidmk_denylist.go")
text = p.read_text(encoding="utf-8")
needle = "var androidmk_allowlist []string = []string{\n"
if needle not in text:
    raise SystemExit("androidmk_allowlist not found")
additions = []
for mk in sorted(Path("external/libhybris").rglob("Android.mk")):
    line = f'\t"{mk.as_posix()}",\n'
    if line not in text:
        additions.append(line)
if additions:
    text = text.replace(needle, needle + "".join(additions), 1)
    p.write_text(text, encoding="utf-8")
    print(f"allowlisted {len(additions)} libhybris Android.mk files")
PYALLOW

echo "=== Add live frogger partition map to hybris-boot ==="
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-fixup-mountpoints.py" \
  hybris/hybris-boot/fixup-mountpoints \
  "$GITHUB_WORKSPACE/port-repo/device/frogger/partition-map.tsv"

echo "=== Make hybris init tolerate asynchronous UFS and Android kernel config ==="
python3 "$GITHUB_WORKSPACE/port-repo/scripts/patch-hybris-init.py" \
  hybris/hybris-boot/init-script
cp hybris/hybris-boot/init-script /build/evidence/device/init-script

echo "=== Align libhybris composer3 NDK dependency with this Android tree ==="
comp3_ver=$(grep -RhoE 'android\.hardware\.graphics\.composer3-V[0-9]+-ndk' \
  hardware/interfaces/graphics/composer 2>/dev/null | sort -Vu | tail -1 || true)
if [[ -n $comp3_ver && -f external/libhybris/compat/hwc2/Android.mk ]]; then
  echo "Using $comp3_ver"
  sed -i "s/android\.hardware\.graphics\.composer3-V[0-9]\+-ndk/${comp3_ver}/g" \
    external/libhybris/compat/hwc2/Android.mk
else
  echo "::warning::Could not identify a composer3 NDK version; leaving libhybris unchanged"
fi

cp device/nothing/frogger/BoardConfig.mk /build/evidence/device/BoardConfig.mk
cp device/nothing/frogger/device.mk /build/evidence/device/device.mk
cp device/nothing/frogger/lineage_frogger.mk /build/evidence/device/lineage_frogger.mk
cp device/nothing/frogger/init/fstab.default /build/evidence/device/fstab.default
cp hybris/hybris-boot/fixup-mountpoints /build/evidence/device/fixup-mountpoints

if ! grep -q '"frogger"' hybris/hybris-boot/fixup-mountpoints; then
  cat > /build/evidence/mountpoints-needed.txt <<'EOF'
No verified frogger partition map exists in hybris-boot/fixup-mountpoints.
Collect this on the booted phone with ADB enabled:
  adb shell ls -l /dev/block/platform/*/by-name/
If permission is denied on a userdebug build, run adb root and repeat.
Do not flash or wipe the device to collect this evidence.
EOF
  echo "::error::frogger mountpoint data was not inserted into hybris-boot"
  exit 1
fi

echo "=== Force Soong graph regeneration for restored state ==="
# NORMALIZE_MTIMES makes restored sources older than cached out/soong files,
# so Soong can otherwise reuse a cached graph built before newly restored
# source projects (like ABI dumps) existed.
rm -f out/soong/build.lineage_frogger.ninja out/build-lineage_frogger.ninja
rm -rf out/soong/release-config

# The trunk_staging release enables NDK ABI monitoring, whose AOSP tag
# prebuilts do not match every LineageOS 23.2 library ABI. This is a port
# build, so skip the NDK ABI dump/diff checks.
python3 - <<'PYABI'
from pathlib import Path
p = Path("build/release/flag_values/trunk_staging/RELEASE_NDK_ABI_MONITORED.textproto")
if p.exists():
    text = p.read_text(encoding="utf-8")
    updated = text.replace("bool_value: true", "bool_value: false")
    if updated != text:
        p.write_text(updated, encoding="utf-8")
        print("disabled RELEASE_NDK_ABI_MONITORED in trunk_staging")
PYABI

if [[ ${PRUNE_REPO:-0} == 1 ]]; then
  rm -rf .repo/project-objects .repo/projects
fi

if [[ ${NORMALIZE_MTIMES:-0} == 1 ]]; then
  find "$SRC" -mindepth 1 \( -path "$SRC/.repo" -o -path "$SRC/out" \) -prune -o -print0 \
    | xargs -0 -n 4000 -P "$(nproc)" touch -h -c -d @946684800
fi

df -h /build | tee /build/evidence/disk-after-patches.txt

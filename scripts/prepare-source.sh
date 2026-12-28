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

echo "=== Apply verified frogger build fixes ==="
bash "$GITHUB_WORKSPACE/port-repo/apply-frogger-patches.sh" "$SRC"

echo "=== Enable system and test API scopes for SDK libraries ==="
python3 - <<'PYSDK'
import re
from pathlib import Path
p = Path("build/soong/java/sdk_library.go")
text = p.read_text(encoding="utf-8")
pattern = re.compile(
    r"func \(module \*SdkLibrary\) generateTestAndSystemScopesByDefault\(\) bool \{\n"
    r"\s*return module\.sdkLibraryProperties\.Generate_system_and_test_apis\n"
    r"\}"
)
if not pattern.search(text):
    raise SystemExit("generateTestAndSystemScopesByDefault not found")
text = pattern.sub(
    "func (module *SdkLibrary) generateTestAndSystemScopesByDefault() bool {\n"
    "\t// The frogger product does not set the legacy SDK-library defaults, but\n"
    "\t// framework modules still consume the generated test API modules.\n"
    "\treturn true\n"
    "}",
    text,
    count=1,
)
p.write_text(text, encoding="utf-8")
print("enabled test API scope for SDK libraries")
PYSDK

# Test suites and unused Google devices are not part of the frogger product,
# but Soong still parses their Android.bp files and fails on defaults that were
# deliberately not synced.
for path in \
  test \
  tools/loganalysis \
  tools/tradefederation \
  device/google \
  packages/modules/DeviceLock/tests \
  external/deqp \
  external/deqp-deps \
  bionic/benchmarks \
  tools/security/fuzzing \
  art/test \
  frameworks/base/libs/WindowManager/Shell/tests; do
  if [[ -e $path ]]; then rm -rf "$path"; fi
done

# Drop every test tree. Soong parses tests even though the frogger product
# never builds them, and several depend on CTS/MTS defaults we do not sync.
find . -path ./.repo -prune -o -path ./build/blueprint -prune \
  -o -type d \( -name test -o -name tests \) \
  -prune -exec rm -rf {} + 2>/dev/null || true

# Catch any remaining blueprint that still references an excluded suite.
# Remove only the offending test modules: external/skia keeps real graphics
# code and cts_defaults test modules in one Android.bp, so deleting the whole
# project would remove libskia from the HAL build.
python3 "$GITHUB_WORKSPACE/port-repo/scripts/prune-missing-defaults.py" "$SRC"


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

if [[ ${PRUNE_REPO:-0} == 1 ]]; then
  rm -rf .repo/project-objects .repo/projects
fi

if [[ ${NORMALIZE_MTIMES:-0} == 1 ]]; then
  find "$SRC" -mindepth 1 \( -path "$SRC/.repo" -o -path "$SRC/out" \) -prune -o -print0 \
    | xargs -0 -n 4000 -P "$(nproc)" touch -h -c -d @946684800
fi

df -h /build | tee /build/evidence/disk-after-patches.txt

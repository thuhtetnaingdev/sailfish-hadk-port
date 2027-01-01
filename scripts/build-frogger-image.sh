#!/usr/bin/env bash
# Build all frogger RPM packages and the flashable Sailfish image inside the SDK.
set -euo pipefail
source "$HOME/.hadk.env"
cd "$ANDROID_ROOT"

TARGET="$VENDOR-$DEVICE-$PORT_ARCH"
REPO="$ANDROID_ROOT/droid-local-repo/$DEVICE"
mkdir -p "$REPO"

echo "=== droid-hal-$DEVICE ==="
rpm/dhd/helpers/build_packages.sh --droid-hal

echo "=== droid-system-$DEVICE ==="
(
  cd "hybris/droid-system-$DEVICE"
  mb2 -t "$TARGET" --no-fix-version --output-dir "$REPO" \
    -s "rpm/droid-system-$DEVICE.spec" build
)
ls -lh "$REPO"/droid-system-"$DEVICE"*.rpm

echo "=== droid-config-$DEVICE ==="
rpm/dhd/helpers/build_packages.sh --configs

echo "=== middleware ==="
sdk-assistant --non-interactive maintain "$TARGET" \
  zypper --non-interactive in pulseaudio pulseaudio-devel

for mw in \
  https://github.com/mer-hybris/libhybris \
  https://github.com/mer-hybris/pulseaudio-modules-droid.git \
  https://github.com/mer-hybris/pulseaudio-modules-droid-hidl.git \
  https://github.com/mer-hybris/mce-plugin-libhybris \
  https://github.com/mer-hybris/qt5-qpa-hwcomposer-plugin
do
  echo "--- $mw ---"
  rpm/dhd/helpers/build_packages.sh --mw="$mw"
done

echo "=== droidmedia ==="
rpm/dhd/helpers/build_packages.sh --gg

echo "=== droid-hal-version-$DEVICE ==="
sdk-assistant --non-interactive maintain "$TARGET" \
  zypper --non-interactive --plus-repo "$REPO" \
  in --allow-unsigned-rpm --force-resolution \
  "droid-hal-$DEVICE" "droid-hal-$DEVICE-kernel" \
  "droid-config-$DEVICE" "droid-config-$DEVICE-sailfish" \
  "droid-config-$DEVICE-preinit-plugin" "droid-config-$DEVICE-pulseaudio-settings" \
  libhybris mce-plugin-libhybris pulseaudio-modules-droid \
  qt5-qpa-hwcomposer-plugin qtscenegraph-adaptation \
  hybris-libsensorfw-qt5 ngfd-plugin-native-vibrator
rpm/dhd/helpers/build_packages.sh --version

echo "=== MIC image ==="
export RELEASE="${SFOS_RELEASE:?}"
export EXTRA_NAME="${EXTRA_NAME:--frogger1}"
rpm/dhd/helpers/build_packages.sh --mic

echo "=== image files ==="
mapfile -t images < <(find "$ANDROID_ROOT" -maxdepth 4 \
  \( -iname '*sailfish*.zip' -o -name 'sfe-*.zip' -o -name 'sfe-*.tar.bz2' \) -print)
if [[ ${#images[@]} -eq 0 ]]; then
  echo "::error::MIC image build failed: no image artifact was produced" >&2
  exit 1
fi
ls -lh "${images[@]}"

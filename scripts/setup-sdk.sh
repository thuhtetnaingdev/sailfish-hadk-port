#!/usr/bin/env bash
# Install the Sailfish OS 5.2 Platform SDK, tooling and the frogger aarch64 target.
set -euo pipefail
: "${SFOS_RELEASE:?}" "${VENDOR:?}" "${DEVICE:?}" "${PORT_ARCH:?}"

export PLATFORM_SDK_ROOT=${PLATFORM_SDK_ROOT:-/srv/sailfishos}
AndroidRoot=${ANDROID_ROOT:-/build/hadk}
SDK="$PLATFORM_SDK_ROOT/sdks/sfossdk"
DL="$HOME/sdk-dl"

sudo mkdir -p "$SDK"
mkdir -p "$DL"

echo "=== Platform SDK chroot ==="
curl -fSL --retry 3 -o "$DL/sfossdk.tar.bz2" \
  https://releases.sailfishos.org/sdk/installers/latest/Jolla-latest-SailfishOS_Platform_SDK_Chroot-i486.tar.bz2
sudo tar --numeric-owner -xjf "$DL/sfossdk.tar.bz2" -C "$SDK"
rm -f "$DL/sfossdk.tar.bz2"
# sdk-chroot bind-mounts the host root at /parentroot.  Expose the compressed
# build volume at the same /build path inside the chroot.
sudo rm -rf "$SDK/build"
sudo ln -s /parentroot/build "$SDK/build"

echo "=== Tooling and $PORT_ARCH target $SFOS_RELEASE ==="
curl -fSL --retry 3 -o "$DL/tooling.tar.7z" \
  "https://releases.sailfishos.org/sdk/targets/Sailfish_OS-${SFOS_RELEASE}-Sailfish_SDK_Tooling-i486.tar.7z"
curl -fSL --retry 3 -o "$DL/target.tar.7z" \
  "https://releases.sailfishos.org/sdk/targets/Sailfish_OS-${SFOS_RELEASE}-Sailfish_SDK_Target-${PORT_ARCH}.tar.7z"

cat > "$HOME/.hadk.env" <<EOF
# Inside sdk-chroot / sb2, access host paths through /parentroot so the build
# target can see the compressed /build volume.
export ANDROID_ROOT="/parentroot$AndroidRoot"
export VENDOR="$VENDOR"
export DEVICE="$DEVICE"
export PORT_ARCH="$PORT_ARCH"
EOF

"$SDK/sdk-chroot" bash -exc "
  ssu lr || true
  sudo ssu dr adaptation0 || true
  sudo zypper --non-interactive mr -d adaptation0 || true
  sudo zypper --non-interactive ref
  sudo zypper --non-interactive in android-tools-hadk kmod createrepo_c zip
  sudo zypper --non-interactive in lvm2 pigz atruncate || true
  sdk-assistant tooling create -y SailfishOS-${SFOS_RELEASE} \"\$HOME/sdk-dl/tooling.tar.7z\"
  sdk-assistant target create -y --tooling SailfishOS-${SFOS_RELEASE} ${VENDOR}-${DEVICE}-${PORT_ARCH} \"\$HOME/sdk-dl/target.tar.7z\"
"

rm -rf "$DL"
echo "Platform SDK ready at $PLATFORM_SDK_ROOT"

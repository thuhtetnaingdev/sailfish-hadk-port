#!/usr/bin/env bash
# Publish the finished frogger product output and kernel metadata for stage 2.
set -euo pipefail
: "${SRC:?}" "${OUT_DIR:?}"

P="$OUT_DIR/target/product/frogger"
[[ -d $P ]] || { echo "::error::Missing product output: $P"; exit 1; }

TAG=stage1-frogger-latest
META=/tmp/frogger-stage1-meta
rm -rf "$META"
mkdir -p "$META/out/target/product/frogger/obj/KERNEL_OBJ"

gh release delete "$TAG" --yes 2>/dev/null || true
gh release create "$TAG" --prerelease --target "$GITHUB_SHA" \
  --title "Stage 1: hybris-23.2 HAL for Nothing Phone (4a) frogger" \
  --notes "Android 16 HADK HAL output from run $GITHUB_RUN_ID. Public state may contain vendor binaries."

for file in hybris-boot.img hybris-recovery.img hybris-init_boot.img vendor_boot.img dtbo.img dtb.img kernel; do
  if [[ -f $P/$file ]]; then
    gh release upload "$TAG" "$P/$file" --clobber
  fi
done

cp /build/state/pinned.xml "$META/pinned.xml"

KERNEL_OBJ=$(find "$P/obj" -type f -path '*KERNEL_OBJ/.config' -print -quit 2>/dev/null)
if [[ -n $KERNEL_OBJ ]]; then
  KO_DIR=$(dirname "$KERNEL_OBJ")
  cp "$KERNEL_OBJ" "$META/out/target/product/frogger/obj/KERNEL_OBJ/.config"
  for extra in include/config/kernel.release modules.builtin modules.order; do
    if [[ -f $KO_DIR/$extra ]]; then
      mkdir -p "$META/out/target/product/frogger/obj/KERNEL_OBJ/$(dirname "$extra")"
      cp "$KO_DIR/$extra" "$META/out/target/product/frogger/obj/KERNEL_OBJ/$extra"
    fi
  done
fi
for initramfs in \
  "$P/obj/ROOT/hybris-boot_intermediates/boot-initramfs.gz" \
  "$P/obj/ROOT/hybris-init_boot_intermediates/boot-initramfs.gz"; do
  if [[ -f $initramfs ]]; then
    rel=${initramfs#"$P/"}
    mkdir -p "$META/out/target/product/frogger/$(dirname "$rel")"
    cp "$initramfs" "$META/out/target/product/frogger/$rel"
  fi
done
if [[ -d $P/obj/include ]]; then
  mkdir -p "$META/out/target/product/frogger/obj"
  cp -a "$P/obj/include" "$META/out/target/product/frogger/obj/"
fi

tar --zstd -cf "$META/frogger-stage1-kernel-meta.tar.zst" \
  -C "$META" out/target/product/frogger/obj
gh release upload "$TAG" "$META/frogger-stage1-kernel-meta.tar.zst" --clobber
gh release upload "$TAG" "$META/pinned.xml" --clobber

export TAG
tar --format=posix -C "$P" -cf - \
  --exclude='./obj' --exclude='./gen' --exclude='./data' --exclude='./testcases' --exclude='./symbols' --exclude='*.img' . \
  | zstd -T0 -3 \
  | split -b 1900M -d -a 3 --filter='"$GITHUB_WORKSPACE/port-repo/scripts/upload-release-chunk.sh" "$TAG" "$FILE"' - frogger-stage1-product.tar.zst.

echo "Published $TAG"

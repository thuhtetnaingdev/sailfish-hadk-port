#!/usr/bin/env bash
# Collect the built kernel config and run the Mer kernel config checker.
set -u
: "${SRC:?}"

cd "$SRC" || exit 1
mkdir -p /build/evidence

cfg=$(find out/target/product/frogger -type f -path '*KERNEL_OBJ*/.config' -print -quit 2>/dev/null)
if [[ -z $cfg ]]; then
  cfg=$(find out/target/product/frogger -type f -name '.config' -print -quit 2>/dev/null)
fi

if [[ -z $cfg ]]; then
  echo "No built kernel .config found; see kernel-build.log" | tee /build/evidence/mer-kernel-check.log
  exit 1
fi

cp "$cfg" /build/evidence/kernel.config
kernel_release=$(find out/target/product/frogger -type f -path '*/include/config/kernel.release' -print -quit 2>/dev/null)
if [[ -n $kernel_release ]]; then
  cp "$kernel_release" /build/evidence/kernel.release
fi

perl hybris/mer-kernel-check/mer_verify_kernel_config "$cfg" \
  > /build/evidence/mer-kernel-check.log 2>&1
rc=$?
echo "$rc" > /build/evidence/mer-kernel-check.exitcode
echo "mer_verify_kernel_config exit code: $rc"
grep -E '^ERROR:' /build/evidence/mer-kernel-check.log || echo "No ERROR lines reported"
exit 0

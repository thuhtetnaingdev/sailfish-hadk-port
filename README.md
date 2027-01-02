
Status: GitHub Actions builds the Sailfish OS image; device bring-up is in progress. A rootfs is installed, but **no successful Sailfish boot has been verified yet**.

- Device: Nothing Phone (4a), codename `frogger`, SM7635, model A069
- Android base: mer-hybris `hybris-23.2`, Android 16, LineageOS 23.2
- Device trees: `justjoshin78/frogger-lineage` branch `frogger-23.2`, pinned in `local_manifests/frogger.xml`
- Target: Sailfish OS 5.2.0.23, `aarch64`
- Build location: GitHub Actions only, never a local Android build

## Current workflow

`Stage 1 - frogger hybris-23.2 HAL` regenerates the Android/hybris boot images and automatically queues `Stage 2 - frogger Sailfish image`, which builds the RPMs and MIC rootfs and publishes `sfos-frogger-latest`.

The active device-fix build is Stage 1 run **`53262438927`** on commit **`ebc7b66`**. Commits `11eba6b` and `ebc7b66` patch hybris init to handle asynchronous UFS device creation, avoid fatal legacy kernel-config/debug reboot loops, preserve failure logs, and make `/init-debug` opt-in. See `PROGRESS.md` for the full build and device history.

## Device state

- With explicit approval, shared userdata was formatted as plain F2FS and the verified Sailfish rootfs was installed at `/data/.stowaways/sailfishos`.
- The first slot-`a` Sailfish boot test bootlooped. Matched Lineage images were then restored on slot `a` with approval so root recovery could collect `pstore` and Nothing `nt_kmsg` diagnostics.
- Slot `b` firmware was not flashed during these slot-`a` experiments. Because userdata is shared and was formatted, Android data is erased and the stock fallback may need fresh setup.
- No further flashing, wiping, repartitioning or unlocking may be done without separate explicit approval.

## Verified sources

- [Official HADK](https://hadk.sailfishos.org/), especially [Building the Android HAL](https://hadk.sailfishos.org/android/), [Packaging Droid HAL](https://hadk.sailfishos.org/droid-hal/), and [Creating the root filesystem](https://hadk.sailfishos.org/mic/)
- [Nothing Open Source kernel](https://github.com/NothingOSS/android_kernel_msm-6.1_nothing_sm7635), branch `sm7635/b/mr_Frogger`
- [Android 16 frogger LineageOS manifest and patches](https://github.com/justjoshin78/frogger-lineage)
- [crDroid frogger tree](https://github.com/crdroidandroid/android_device_nothing_frogger), Android 17, used only as a reference because it is newer than the current HADK base
- [Disk cleanup action](https://github.com/TukangHantam/optimize-build-space)
- [Relay CI reference](https://github.com/vgs499p/lineageos-r5q-ci)
- [Full Sailfish CI reference](https://github.com/sonpt98/sailfishos-r8q)

## Device evidence and CI state

The live A069 partition map is committed in `device/frogger/partition-map.tsv`; `scripts/patch-fixup-mountpoints.py` inserts it into `hybris-boot/fixup-mountpoints`. The relay design allows up to 360 minutes per stage and saves resumable state when a build times out. Public state and releases must be reviewed for proprietary vendor binaries before publication.

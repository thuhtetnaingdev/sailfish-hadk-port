# Sailfish OS for Nothing Phone (4a) `frogger`

Status: initial GitHub Actions bring-up. No bootable Sailfish OS image has been built yet.

- Device: Nothing Phone (4a), codename `frogger`, SM7635, model A069
- Android base: mer-hybris `hybris-23.2`, Android 16, LineageOS 23.2
- Device trees: `justjoshin78/frogger-lineage` branch `frogger-23.2`, pinned in `local_manifests/frogger.xml`
- Target: Sailfish OS 5.2.0.23, `aarch64`
- Build location: GitHub Actions only, never a local build

## Verified sources

- [Official HADK](https://hadk.sailfishos.org/), especially [Building the Android HAL](https://hadk.sailfishos.org/android/), [Packaging Droid HAL](https://hadk.sailfishos.org/droid-hal/), and [Creating the root filesystem](https://hadk.sailfishos.org/mic/)
- [Nothing Open Source kernel](https://github.com/NothingOSS/android_kernel_msm-6.1_nothing_sm7635), branch `sm7635/b/mr_Frogger`
- [Android 16 frogger LineageOS manifest and patches](https://github.com/justjoshin78/frogger-lineage)
- [crDroid frogger tree](https://github.com/crdroidandroid/android_device_nothing_frogger), Android 17, used only as a reference because it is newer than the current HADK base
- [Disk cleanup action](https://github.com/TukangHantam/optimize-build-space)
- [Relay CI reference](https://github.com/vgs499p/lineageos-r5q-ci)
- [Full Sailfish CI reference](https://github.com/sonpt98/sailfishos-r8q)

## Current workflow

`Frogger HADK probe` is manually triggered from GitHub Actions. It prepares a compressed build volume, syncs the pinned HADK and frogger sources, applies the Sailfish and frogger patches, attempts the stock kernel build, and uploads the build log plus `mer-kernel-check` results. A green workflow is required before calling the kernel build successful.

The first probe deliberately does not build `hybris-boot`; it collects kernel evidence first. The live A069 by-name map is now committed in `device/frogger/partition-map.tsv`, and `scripts/patch-fixup-mountpoints.py` inserts it into `hybris-boot/fixup-mountpoints`. The next CI stage can build `hybris-boot`.

## Device evidence

The map was read from the connected A069 with:

```bash
adb shell ls -l /dev/block/by-name/
```

The phone was on slot `_b` and running Android 17 when collected. The GPT labels are hardware-level; the intended Android base for this port remains Android 16. No flash or wipe was performed.

## CI budget and public state

The relay design allows up to 360 minutes per stage. The probe creates no public releases. Any later relay state must be reviewed for proprietary vendor binaries before publication. Final Sailfish images are not published yet.

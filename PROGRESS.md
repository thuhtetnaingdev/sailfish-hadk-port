# Port progress

Last updated: 2026-12-30 14:01 UTC

## Goal

Port Sailfish OS 5.2.0.23 (`aarch64`) to Nothing Phone (4a), codename `frogger`, using the official HADK with LineageOS 23.2 / Android 16 and the pinned `justjoshin78/frogger-lineage` device, kernel, vendor and hardware sources.

Builds run only in GitHub Actions. The phone remains untouched: no flashing, wiping, repartitioning or unlocking has been done.

## Completed

- Created the public repository and relay CI workflows in `thuhtetnaingdev/sailfish-hadk-port` on `main`.
- Configured the stage 1 build workflow with a 360-minute job timeout, a 340-minute build budget and relay hand-off if the budget runs out.
- Pinned the HADK, LineageOS, frogger device, kernel, vendor and hardware projects in `local_manifests/frogger.xml`.
- Mapped the live `frogger` partition names into `hybris/hybris-boot/fixup-mountpoints` with `scripts/patch-fixup-mountpoints.py`.
- Made dependency installation and source sync reliable in CI.
- Applied the HADK and frogger patches, added the SDK API scope fix and the frogger partition map.
- Fixed missing Soong modules by restoring the needed AOSP test, Trusty, font, bundletool and VNDK projects instead of pruning modules.
- Removed the unused ART run-test `rewrapper` reference with `scripts/patch-art-run-tests.py`.
- Fixed the disabled Trusty TEE packaging rule without removing the Trusty test VM modules.
- Fixed libhybris for Android 16 with `scripts/patch-libhybris-android16.py`:
  - numeric Android version checks instead of the `Baklava` codename;
  - media feature flags defined before first use, removing the stale `libmedialogservice` dependency;
  - corrected `LOCAL_STATIC_LIBRARIES` for the input compatibility layer and its test.
- Verified that the Soong build graph passes (`m nothing`) and reaches the Kati/Make graph stage.
- Diagnosed stage 1 run `52456195012` (commit `c6df8e2`): the Kati graph failed only because the `webview` PRODUCT_PACKAGE had been removed from the manifest, and droidmedia/hybris-boot still compared the non-numeric `PLATFORM_VERSION=Baklava`.
- Restored the LineageOS WebView patches and arm/arm64 prebuilt projects in `local_manifests/frogger.xml`.
- Added `scripts/patch-hybris-android16.py` to normalize Android 16 version checks in `external/droidmedia` and `hybris/hybris-boot`, and to skip the obsolete audioflingerglue target when its project is absent.
- Latest pushed commit: `1dbd832` (`Fix Android 16 version checks in droidmedia and hybris-boot, restore webview`).

## In progress

- Stage 1 CI run `52765252241` was dispatched for commit `1dbd832`.
- As of the timestamp above, the run is in progress. It will sync sources, apply patches, run the Soong/Kati graph check (`m nothing`), attempt `hybris-hal droidmedia`, and build Android partition images if time remains.

## Not finished yet

- No successful `hybris-hal` or `droidmedia` build yet. The latest WebView and Android 16 version fixes still need CI verification and possible compiler fixes.
- No Sailfish OS or HAL artifacts exist yet, and no GitHub release has been published.
- Android partition image build, stage 1 packaging and the stage 2 Sailfish image build are still pending.
- Installing anything on the phone requires a separate explicit approval.

## Next steps

1. Watch stage 1 run `52765252241`.
2. If it fails, inspect the first real Kati or compiler error, fix the root cause, push, and rerun.
3. When `hybris-hal` and `droidmedia` succeed, verify the artifacts and continue with the partition images and the Sailfish image stage.

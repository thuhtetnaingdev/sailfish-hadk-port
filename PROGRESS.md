# Port progress

Last updated: 2026-12-31 11:12 UTC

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
- Restored the LineageOS WebView patches and arm/arm64 prebuilt projects in `local_manifests/frogger.xml`.
- Added `scripts/patch-hybris-android16.py` to normalize Android 16 version checks in `external/droidmedia` and `hybris/hybris-boot`, skip the obsolete audioflingerglue target when absent, and resolve host `xmllint`.
- Verified stage 1 run `52765252241` (commit `1dbd832`): `m nothing`, the Kati/Make graph and expat/Soong configuration all passed, and the build ran `hybris-hal droidmedia` for 1 h 22 min to 56% (21,212/37,810 actions).
- Fixed the run `52765252241` failure: Android 16 `neverallow dumpstate vold:binder call` triggered by `device/qcom/sepolicy/generic/private/dumpstate.te`, removed with `scripts/patch-qcom-sepolicy.py`.
- Verified stage 1 run `52790773690` (commit `3db076a`): passed Soong/Kati and built 84% (31,970/37,763 actions) of `hybris-hal droidmedia`, including the previous sepolicy neverallow.
- Diagnosed the run `52790773690` failure: Android 16 `plat_sepolicy_genfs_202604.cil` labels `/class/typec` as `sysfs_typec`, conflicting with the Qualcomm vendor `genfscon sysfs /class/typec` rule in `device/qcom/sepolicy_vndr/sm8650/generic/vendor/common/genfs_contexts`.
- Extended `scripts/patch-qcom-sepolicy.py` to drop the duplicate Qualcomm `/class/typec` genfscon while keeping `/class/typec/usbc0`.
- Updated the stage 1 workflow to save `out/` state after build failures, so future reruns can resume with `state_tag=state-frogger-<run id>`.
- Made apt operations resilient to slow Ubuntu mirrors with 25-minute per-attempt timeouts and retry settings.
- Latest pushed commit: `faf41f0` (`Update droidmedia fake services for Android 16 QPR2 AIDL changes`).

## In progress

- Run `52934212656` restored state, completed `hybris-hal droidmedia` successfully, and moved on to the Android partition-image graph (`systemimage`, `vendorimage`, `productimage`, `systemextimage`, `odmimage`, `vendor_dlkmimage`, `system_dlkmimage`, 112,086 actions). It reached 19% (21,863 actions) and failed in ART because the HADK bionic TLS patch disables `TLS_SLOT_ART_THREAD_SELF`.
- Fixed earlier droidmedia/Android 16 QPR2 issues: linked `libcameracompatbilityinfo` into `libdroidmedia`, added `com.android.window.flags.window-aconfig_flags_c_lib` to `minimediaservice`, and preserved global `XMLLINT`.
- Patched `art/runtime/thread-current-inl.h`, `thread.cc` and `thread_list.cc` to use the pthread TLS-key path on Bionic so ART compiles with the hybris bionic TLS layout; also fixed the private `HYBRIS_XMLLINT` lookup to avoid the PATH-tool wrapper.
- The failed run saved build state as release `state-frogger-52934212656` (7 assets, ~9 GB).
- Stage 1 CI run `52953907594` was dispatched for commit `8e1f782` with `state_tag=state-frogger-52934212656` to resume the partition-image build.
- As of the timestamp above, the resumed run is queued/in progress.

## Not finished yet

- `hybris-hal` and `droidmedia` now build successfully; Android partition images are still in progress.
- No Sailfish OS or HAL artifacts exist yet, and no GitHub release has been published.
- Android partition image build, stage 1 packaging and the stage 2 Sailfish image build are still pending.
- Installing anything on the phone requires a separate explicit approval.

## Next steps

1. Watch resumed stage 1 run `52953907594` and continue fixing any partition-image or Stage 2 errors.
2. If it fails, use the saved `state-frogger-<run id>` release when resuming, inspect the first real error, fix the root cause, push, and rerun with `state_tag`.
3. When `hybris-hal` and `droidmedia` succeed, verify the artifacts and continue with the partition images and the Sailfish image stage.

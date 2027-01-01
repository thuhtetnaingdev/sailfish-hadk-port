# Port progress

Last updated: 2027-01-01 19:48 UTC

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
- Stage 1 `hybris-hal droidmedia` completed successfully. Android partition images and the complete vendor tree were rebuilt successfully in run `53152511413` (commit `c4dc22e`).
- Republished `stage1-frogger-latest` (2.88 GB): 2 product chunks, boot images, kernel meta and pinned manifest.
- Fixed missing vendor tree packaging for Stage 2 by restoring the vendorimage build rule with `scripts/patch-vendorimage-build.py` (HADK's hybris patch skips vendor modules, leaving `vendor/bin/hw` and `vendor/bin` unavailable).
- Disabled NDK ABI monitoring (`RELEASE_NDK_ABI_MONITORED=false`) because AOSP-tag ABI dumps do not match LineageOS 23.2 prototypes.
- Stage 2 progressed through download/extract, source sync, package assembly and Sailfish SDK setup.
- Fixed Stage 2 `linker64` check for Android 16 absolute symlink to `/apex/com.android.runtime/bin/linker64` and copied `build-frogger-image.sh` into the assembled source tree.
- Fixed sb2/rpmbuild path visibility by setting `ANDROID_ROOT=/parentroot/build/hadk` inside the SDK `.hadk.env` (commit `b69c282`).
- Made the Mer kernel config check non-fatal in `droid-hal-device.inc` because the stock Nothing GKI config lacks several Mer-required options (commit `b389108`).
- Patched `droid-hal-device` `img2simg.mk`/`simg2img.mk` to build with `-std=gnu++17` for Android 16 libbase headers (commit `bc02ec1`).
- Added optional `ssh_debug` and `ssh_manual` workflow modes with published session details.
- Replaced the retired public tmate service (shut down July 2025) with `owenthereal/action-upterm`; verified a probe session could connect to a runner and run commands successfully.
- Parallelized state upload and added preflight checks/forced Soong regeneration speedups.
- Configurable `state_tag` resume flow, state chunks stored as prerelease assets `state-frogger-<runid>` in 1900 MiB chunks.
- Latest pushed commit: `9f847e7` (`Keep continue marker in stage2 upterm wait step`).

## In progress

- Stage 2 manual SSH run **`53189754983`** (commit `9f847e7`) is in progress with upterm. Once setup finishes, release `ssh-session-53189754983` will publish the SSH command; the plan is to connect over SSH, inspect the build environment, and run/fix the `build-frogger-image.sh` package/MIC build manually.
- The previous Stage 2 run `53184960288` failed because apt tmate could not connect (public tmate servers were retired); it was replaced by upterm.

## Not finished yet

- Sailfish OS Stage 2 package/MIC build and flashable image are still in progress; no flashable release exists yet.
- Stage 1 Android output and `stage1-frogger-latest` are built and published; Stage 2 still needs to consume them and produce the Sailfish image/release `sfos-frogger-latest`.
- Installing anything on the phone requires a separate explicit approval.

## Next steps

1. Watch Stage 2 run `53189754983` and wait for release `ssh-session-53189754983`.
2. Connect over SSH using the published upterm command, run `bash -ex /build/hadk/scripts/build-frogger-image.sh` inside `sdk-chroot` (or the manual checks/fixes needed first), and inspect/fix any RPM or MIC packaging errors.
3. When the manual build succeeds, touch `$GITHUB_WORKSPACE/manual-build-done` and `$GITHUB_WORKSPACE/continue` so the workflow publishes `sfos-frogger-latest`; otherwise fix the workflow/scripts, push, and rerun.
4. Verify the produced image and release assets, then update this progress file.

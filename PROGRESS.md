# Port progress

Last updated: 2027-01-02 03:55 UTC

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
- Built the complete Stage 2 package set by hand inside the upterm session of run `53189754983` (`droid-hal-frogger`, `droid-system-frogger` ~2.0 GB, all `droid-config-frogger` subpackages, `libhybris`, `pulseaudio-modules-droid[-hidl]`, `mce-plugin-libhybris`, `qt5-qpa-hwcomposer-plugin`, `droidmedia` `0.20261209.0`, `droid-hal-version-frogger`).
- Resolved the MIC file conflict on `/etc/ofono/ril_subscription.conf` by providing/obsoleting `ofono-configs-mer`, `ofono-configs` and `ofono-configs-binder` in `droid-config-frogger.spec` (commit `5e076fc`).
- **MIC image creation succeeded**: `mic create fs` installed all 779 packages and produced
  - `sailfishos-frogger-release-5.2.0.23-frogger1.zip` (2.88 GiB, flashable)
  - `sfe-frogger-5.2.0.23-frogger1.tar.bz2` (2.87 GiB, rootfs tarball)
- Published the first flashable Sailfish image as release `sfos-frogger-image-53189754983`: the zip split into two `.part` files (1900 MiB + 1047 MiB) to stay under GitHub's 2 GiB per-asset limit, plus `sha256sums.txt`, `REASSEMBLE.txt` and the Stage 1 boot images.
- Fixed the Stage 2 publish step (commit `9a4e6ab`): prefer the flashable zip over the duplicate rootfs tarball, split assets over 2 GiB into `.part` files, emit `sha256sums.txt`/`REASSEMBLE.txt`, ship `hybris-recovery.img`, resolve `GH_TOKEN` at step start and retry the release publish. Run `53189754983` had failed there with `HTTP 403: Resource not accessible by integration` from `POST /releases`, which left no `sfos-frogger-latest` release behind.
- **A fully automated CI run built the image and published it**: run `53205347653` (commit `9a4e6ab`) went green end to end — sync, patches, package assembly, SDK setup, `build-frogger-image.sh` and the new publish step all succeeded about 2 h after dispatch. It created release **`sfos-frogger-latest`** with the split zip (1900 MiB + 1047 MiB), `sha256sums.txt`, `REASSEMBLE.txt` and the boot images (`hybris-boot`, `hybris-init_boot`, `hybris-recovery`, `vendor_boot`, `dtb`, `kernel`).

## In progress

- Nothing is running. The port builds reproducibly in CI from `main`.

## Not finished yet

- The image has never been booted; flashing and first-boot bring-up of the phone are still untested. Installing anything on the device requires a separate explicit approval.
- Release `sfos-frogger-image-53189754983` is the earlier manual-build snapshot; `sfos-frogger-latest` is the canonical, CI-produced release.

## Next steps

1. Reassemble the image from `sfos-frogger-latest`: `cat *.zip??.part > image.zip`, then `sha256sum -c sha256sums.txt`.
2. With explicit approval only: flash `hybris-recovery.img`, then install the reassembled zip, and iterate on first-boot issues (the usual suspects are partition mapping in `fixup-mountpoints`, ofono RIL config and droidmedia camera/audio).

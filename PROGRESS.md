# Port progress

Last updated: 2027-01-02 08:41 UTC

## Goal

Port Sailfish OS 5.2.0.23 (`aarch64`) to Nothing Phone (4a), codename `frogger`, using the official HADK with LineageOS 23.2 / Android 16 and the pinned `justjoshin78/frogger-lineage` device, kernel, vendor and hardware sources.

Builds run only in GitHub Actions. Device writes have been performed only with explicit approval. Slot-`a` experiments have not flashed slot-`b` firmware, but shared userdata was formatted as plain F2FS with approval; Android data is erased and the stock fallback may need fresh setup.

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

### Device bring-up and bootloop diagnosis

- With explicit approval, formatted shared userdata as plain F2FS and installed the verified rootfs at `/data/.stowaways/sailfishos` (6.0 GiB). The archive SHA-256 is `be9ad3bdc63b247a9208b5260fa298060fcd49ed55ee6f38b4d39902a21f7a45`; init, preinit, system/vendor trees and ownership were verified.
- The first slot-`a` Sailfish test used the original hybris images and verified OTA DTBO `f467b640f803a902415ef72178b79a300c55ab7c734b6d2362fc964c48966404`. It bootlooped; this is **not** a successful Sailfish boot. The matched Lineage boot set was subsequently restored on slot `a` with approval to regain root recovery and collect logs. Slot `b` firmware was not flashed.
- `pstore` and Nothing's `nt_kmsg` history showed repeated `/dev/sda13: Can't open blockdev` and USB UDC failures. The kernel has devtmpfs/uevent helper disabled, hybris could scan before UFS appeared, its legacy config check forced debug/reboot, and the packaged unsubstituted `/init-debug` template could override preinit.
- Commits `11eba6b` and `ebc7b66` add a reproducible CI init patch: wait/rescan and explicitly create the data block node, make legacy config warnings non-fatal, preserve mount-failure logs in `/dev/kmsg`, and make `init-debug` opt-in through `init_enter_debug`.

## In progress

- Stage 1 run **`53262438927`** (commit **`ebc7b66`**) is rebuilding the hybris images with the complete init fix. Its patch step passed; Stage 2 is queued automatically after a successful Stage 1. Earlier run `53261574188` was cancelled during source sync so it could not produce an incomplete image.

## Not finished yet

- No successful Sailfish boot has occurred. The regenerated boot images and rootfs must be downloaded, hash-checked and tested with new explicit approval.
- Release `sfos-frogger-image-53189754983` is the earlier manual-build snapshot; `sfos-frogger-latest` remains the canonical CI release until the corrected build publishes a replacement.

## Next steps

1. Wait for Stage 1 `53262438927` and its auto-queued Stage 2 run; inspect any failure rather than flashing an unverified image.
2. Download the new `stage1-frogger-latest` and `sfos-frogger-latest`, verify hashes, and inspect the regenerated initramfs for the device-wait and opt-in-debug patches.
3. With separate explicit approval, test only the verified slot-`a` boot set while preserving recovery, AVB metadata, slot `b` and the installed rootfs. Collect `nt_kmsg`/`pstore` if it fails again.

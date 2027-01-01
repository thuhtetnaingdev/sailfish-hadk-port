%define device frogger
%define vendor nothing
%define disable_docs_package 1

%define vendor_pretty Nothing
%define device_pretty Nothing Phone (4a)

%define droid_target_aarch64 1
%define installable_zip 1
%define enable_dtbo_update 1
%define enable_init_boot_update 1
%define enable_vendor_boot_update 1

# Android 16 frogger uses a dynamic super partition.  The Android trees are
# installed by droid-system-frogger, so do not create fstab entries for the
# logical partitions.
%define makefstab_skip_entries / /system /system_ext /product /vendor /odm /vendor_dlkm /system_dlkm /metadata

# Keep only the top-level entries that droid-hal-device itself packages.  The
# rest (system, vendor, product, odm, vendor_dlkm, system_dlkm and any Android
# root stragglers) belongs to droid-system-frogger or is unused.
%define custom_install_cmds \
cd $RPM_BUILD_ROOT && \
for e in * .[!.]*; do case "$e" in \
  sbin|data|apex|bootstrap-apex|boot|lib|usr|etc|var|init-debug|*.rc) ;; \
  *) rm -rf -- "$e" ;; \
esac; done\
%{nil}

%include rpm/dhd/droid-hal-device.inc

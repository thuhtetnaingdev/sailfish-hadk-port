Name:       droid-system-frogger
Summary:    Android 16 system, vendor and product trees for Nothing Phone (4a)
Version:    1
Release:    1
License:    Proprietary
Provides:   droid-system
AutoReqProv: no

%define __find_provides %{nil}
%define __find_requires %{nil}
%define __requires_exclude ^.*$
%define _build_id_links none
%define __strip /bin/true
%define __os_install_post %{nil}
%define debug_package %{nil}

%description
Android 16 (hybris-23.2 / LineageOS 23.2) system, vendor, product, system_ext,
odm and dlkm trees for Nothing Phone (4a) frogger, installed directly into the
Sailfish OS rootfs instead of relying on the dynamic super partition.

%prep
# The tree is already unpacked in sparse/.

%build
# Prebuilt by the Stage 1 Android build.

%install
rm -rf %{buildroot}
mkdir -p %{buildroot}
cp -a sparse/. %{buildroot}/
mkdir -p %{buildroot}/vendor/firmware_mnt
mkdir -p %{buildroot}/vendor/dsp
mkdir -p %{buildroot}/vendor/bt_firmware
mkdir -p %{buildroot}/mnt/vendor/persist
mkdir -p %{buildroot}/mnt/vendor/qmcs
mkdir -p %{buildroot}/mnt/vendor/spunvm
mkdir -p %{buildroot}/mnt/vendor/nt_log
mkdir -p %{buildroot}/mnt/product/nt_log

%post
[ -d /vendor/bin ] && chown -R 0:2000 /vendor/bin 2>/dev/null || :
[ -d /system/bin ] && chown -R 0:2000 /system/bin 2>/dev/null || :

%files
%defattr(-,root,root,-)
/system
/vendor
/odm
/system_ext
/product
/vendor_dlkm
/system_dlkm
/mnt/vendor/persist
/mnt/vendor/qmcs
/mnt/vendor/spunvm
/mnt/vendor/nt_log
/mnt/product/nt_log

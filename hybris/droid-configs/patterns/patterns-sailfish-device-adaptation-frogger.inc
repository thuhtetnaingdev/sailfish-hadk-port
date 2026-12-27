%package -n patterns-sailfish-device-adaptation-frogger
Summary: Jolla HW Adaptation frogger
Requires: droid-hal-frogger
Requires: droid-hal-frogger-img-boot
Requires: droid-hal-frogger-init_boot
Requires: droid-hal-frogger-vendor_boot
Requires: droid-hal-frogger-kernel-modules
Requires: droid-hal-frogger-kernel-dtbo
Requires: droid-system-frogger
Requires: droid-config-frogger-sailfish
Requires: droid-config-frogger-pulseaudio-settings
Requires: droid-config-frogger-policy-settings
Requires: droid-config-frogger-preinit-plugin
Requires: droid-config-frogger-flashing
Requires: droid-config-frogger-bluez5
Requires: droid-hal-version-frogger

# Hybris packages
Requires: libhybris-libEGL
Requires: libhybris-libGLESv2
Requires: libhybris-libwayland-egl

# Sensors
Requires: hybris-libsensorfw-qt5

# Vibra
Requires: ngfd-plugin-native-vibrator
Requires: libngf-qt5-qtfeedback

# Needed for /dev/touchscreen symlink
Requires: qt5-plugin-generic-evdev

Requires: pulseaudio-modules-droid
Requires: pulseaudio-modules-droid-hidl

# for audio recording to work:
Requires: qt5-qtmultimedia-plugin-mediaservice-gstmediacapture

# These need to be per-device due to differing backends (fbdev, eglfs, hwc, ..? )
Requires: qt5-qtwayland-wayland_egl
Requires: qt5-qpa-hwcomposer-plugin
Requires: qtscenegraph-adaptation

# For hybris devices with droidmedia, see HADK pdf for more information
Requires: gstreamer1.0-droid
Obsoletes: gmp-droid

# This is needed for notification LEDs
Requires: mce-plugin-libhybris

# USB mode controller
Requires: usb-moded

# hammerhead, grouper, and maguro use this in scripts, so include for all
Requires: rfkill

# enable device lock and allow to select untrusted software
Requires: jolla-devicelock-daemon-encsfa

# For GPS
Requires: geoclue-provider-hybris

%description -n patterns-sailfish-device-adaptation-frogger
Pattern with packages for frogger HW Adaptation

%files -n patterns-sailfish-device-adaptation-frogger

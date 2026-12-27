%define device frogger
%define vendor nothing

%define vendor_pretty Nothing
%define device_pretty Nothing Phone (4a)

%define community_adaptation 1
%define android_version_major 16

# 1224x2720 on a 6.78 inch panel, roughly 444 ppi.  Jolla Phone is 245 ppi.
%define pixel_ratio 1.75

%include droid-configs-device/droid-configs.inc
%include patterns/patterns-sailfish-device-adaptation-frogger.inc
%include patterns/patterns-sailfish-device-configuration-frogger.inc

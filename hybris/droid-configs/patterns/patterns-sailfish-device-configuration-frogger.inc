%package -n patterns-sailfish-device-configuration-frogger
Summary: Jolla Configuration frogger
Requires: patterns-sailfish-device-configuration-common-frogger
Requires: patterns-sailfish-device-adaptation-frogger

# For devices with cellular modem.
Requires: patterns-sailfish-cellular-apps

# Early stages of porting benefit from these:
Requires: patterns-sailfish-device-tools

Requires: sailfish-content-graphics-z%{icon_res}

# Introduced starting Sailfish OS 2.0.4.x:
# 3rd party accounts like Twitter, VK, cloud services, etc
Requires: jolla-settings-accounts-extensions-3rd-party-all

# Introduced starting Sailfish OS 2.1.1.26
# Required for Jolla Store Access
Requires: patterns-sailfish-consumer-generic

# For Mozilla location services (online)
Requires: geoclue-provider-mlsdb

%description -n patterns-sailfish-device-configuration-frogger
Pattern with packages for frogger configurations

%files -n patterns-sailfish-device-configuration-frogger

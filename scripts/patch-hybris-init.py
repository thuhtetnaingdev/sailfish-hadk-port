#!/usr/bin/env python3
"""Make hybris init tolerate Frogger's asynchronous UFS and Android kernel config.

Frogger's kernel has devtmpfs and the uevent helper disabled.  The stock
hybris one-shot mdev scan can therefore run before sda13 appears, and its
legacy kernel-config check forces a USB debug reboot for options that are
intentionally absent on this Android kernel.  Patch the init script in the
CI source tree; do not edit generated initramfs images locally.
"""
from __future__ import annotations

import sys
from pathlib import Path


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        print(f"already patched {label}")
        return text
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"expected exactly one {label} block, found {count}")
    print(f"patched {label}")
    return text.replace(old, new, 1)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(f"usage: {sys.argv[0]} /path/to/hybris-boot/init-script")
    path = Path(sys.argv[1])
    text = path.read_text(encoding="utf-8")

    # Mer's legacy check rejects several options which this Android kernel
    # intentionally does not provide.  Keep the function available for other
    # devices, but do not let it force Frogger into the USB debug reboot path.
    text = replace_once(
        text,
        "    check_kernel_config\n\n    bootsplash\n",
        "    # Frogger: legacy Mer config warnings are non-fatal (see droid-hal-device).\n"
        "    # check_kernel_config disabled to avoid a debug/reboot loop on Android kernels.\n\n"
        "    bootsplash\n",
        "non-fatal kernel config check",
    )

    helper = '''ensure_data_partition() {
    [ -n "$DATA_PARTITION" ] || return 0
    dev=${DATA_PARTITION##*/}
    attempt=0
    while [ $attempt -lt 30 ]; do
        if [ -b "$DATA_PARTITION" ]; then
            return 0
        fi
        if [ -r "/sys/class/block/$dev/dev" ]; then
            # UFS can probe after the initial one-shot mdev scan.  Rescan and
            # also create the node explicitly when devtmpfs is unavailable.
            mdev -s
            if [ ! -b "$DATA_PARTITION" ]; then
                devnum=$(cat "/sys/class/block/$dev/dev")
                major=${devnum%:*}
                minor=${devnum#*:}
                mknod "$DATA_PARTITION" b "$major" "$minor" 2>/dev/null
            fi
            [ -b "$DATA_PARTITION" ] && return 0
        fi
        sleep 1
        attempt=$((attempt + 1))
    done
    echo "hybris: timed out waiting for $DATA_PARTITION" > /dev/kmsg
    cat /proc/partitions > /dev/kmsg 2>&1
    return 1
}

'''
    marker = 'mount_stowaways() {\n    echo "########################## mounting stowaways"\n'
    if helper not in text:
        text = replace_once(text, marker, helper + marker, "data-partition wait helper")
    else:
        print("already patched data-partition wait helper")

    text = replace_once(
        text,
        'mount_stowaways() {\n    echo "########################## mounting stowaways"\n',
        'mount_stowaways() {\n    echo "########################## mounting stowaways"\n'
        "    ensure_data_partition || true\n",
        "data-partition wait call",
    )

    # If a future device still fails, preserve the complete init trace in the
    # kernel log before hybris enters its USB debug/reboot path.
    text = replace_once(
        text,
        "\tmount $DATA_PARTITION /data\n",
        '\tif ! mount $DATA_PARTITION /data; then\n'
        '\t    echo "hybris: mount failed for $DATA_PARTITION" > /dev/kmsg\n'
        '\t    ls -l /dev > /dev/kmsg 2>&1\n'
        '\t    cat /proc/partitions > /dev/kmsg 2>&1\n'
        '\t    cat /init.log > /dev/kmsg 2>&1\n'
        '\tfi\n',
        "mount failure diagnostics",
    )

    # droid-hal packages init-debug from the unsubstituted source template.
    # Do not let that optional debug helper override the real preinit unless
    # debugging was explicitly requested with init_enter_debug.
    text = replace_once(
        text,
        '    if [ -f "/target/init-debug" ]; then\n',
        '    if [ -f "/target/init-debug" ] && [ -f "/target/init_enter_debug" ]; then\n',
        "opt-in init-debug selection",
    )

    path.write_text(text, encoding="utf-8")
    print(f"updated {path}")


if __name__ == "__main__":
    main()

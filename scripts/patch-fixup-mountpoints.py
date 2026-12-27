#!/usr/bin/env python3
"""Insert a device case into hybris-boot/fixup-mountpoints from a live by-name map."""

import argparse
import re
from pathlib import Path


def load_map(path: Path) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#") or line.startswith("label\t"):
            continue
        label, device = line.split("\t", 1)
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", label):
            raise ValueError(f"Unsafe partition label: {label!r}")
        if not re.fullmatch(r"/dev/block/[A-Za-z0-9]+", device):
            raise ValueError(f"Unsafe block device for {label}: {device!r}")
        rows.append((label, device.rsplit("/", 1)[-1]))
    if not rows:
        raise ValueError(f"No partition rows in {path}")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("fixup_mountpoints", type=Path)
    parser.add_argument("partition_map", type=Path)
    parser.add_argument("--device", default="frogger")
    args = parser.parse_args()

    target = args.fixup_mountpoints
    text = target.read_text(encoding="utf-8")
    marker = f'    "{args.device}")'
    if marker in text:
        print(f"{args.device} case already present in {target}")
        return

    rows = load_map(args.partition_map)
    block = [marker, "        # Generated from device/frogger/partition-map.tsv (live A069 evidence).", "        sed -i \\"]
    for label, device in rows:
        continuation = " \\"
        block.append(f"            -e 's block/bootdevice/by-name/{label} {device} '{continuation}")
        block.append(f"            -e 's block/by-name/{label} {device} '{continuation}")
    block.extend(['            "$@"', "        ;;", ""])
    insertion = "\n".join(block) + "\n"

    unknown_case = text.rfind("\n    *)\n")
    if unknown_case < 0:
        raise SystemExit(f"Could not find the unknown-device case in {target}")
    target.write_text(text[: unknown_case + 1] + insertion + text[unknown_case + 1 :], encoding="utf-8")
    print(f"Inserted {len(rows)} frogger partition mappings into {target}")


if __name__ == "__main__":
    main()

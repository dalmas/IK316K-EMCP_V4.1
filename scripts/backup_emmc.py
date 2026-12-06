#!/usr/bin/env python3
"""Back up the verified IK316Q-EMCP_V4.1 eMMC partitions over root ADB."""

from __future__ import annotations

import argparse
import csv
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
BACKUP_DIR = REPO_ROOT / "docs/hardware/backups"
SECTOR_BYTES = 512
EXPECTED_USER_AREA_SECTORS = 15_269_888
SPACE_RESERVE_BYTES = 512 * 1024 * 1024
MANIFEST_FIELDS = ("name", "device", "sector_size_bytes", "sectors", "bytes", "sha256")

# UDISK (mmcblk0p17), RPMB, and the whole-disk GPT are intentionally excluded.
PARTITIONS = (
    ("bootloader", "mmcblk0p1", 65_536),
    ("env", "mmcblk0p2", 32_768),
    ("boot", "mmcblk0p3", 65_536),
    ("super", "mmcblk0p4", 4_194_304),
    ("misc", "mmcblk0p5", 32_768),
    ("recovery", "mmcblk0p6", 65_536),
    ("cache", "mmcblk0p7", 1_822_720),
    ("vbmeta", "mmcblk0p8", 32_768),
    ("vbmeta_system", "mmcblk0p9", 32_768),
    ("vbmeta_vendor", "mmcblk0p10", 32_768),
    ("metadata", "mmcblk0p11", 32_768),
    ("private", "mmcblk0p12", 32_768),
    ("frp", "mmcblk0p13", 1_024),
    ("empty", "mmcblk0p14", 31_744),
    ("media_data", "mmcblk0p15", 32_768),
    ("Reserve0", "mmcblk0p16", 32_768),
    ("mmcblk0boot0", "mmcblk0boot0", 8_192),
    ("mmcblk0boot1", "mmcblk0boot1", 8_192),
)


def run_adb(serial: str, *args: str) -> bytes:
    result = subprocess.run(
        ["adb", "-s", serial, *args],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"ADB command failed ({args[0]}): {detail}")
    return result.stdout


def find_single_device() -> str:
    result = subprocess.run(
        ["adb", "devices"],
        cwd=REPO_ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"`adb devices` failed: {result.stderr.strip()}")

    entries = [line.split() for line in result.stdout.splitlines()[1:] if line.strip()]
    if len(entries) != 1 or len(entries[0]) < 2 or entries[0][1] != "device":
        raise RuntimeError(
            "Expected exactly one authorized ADB device. Check `adb devices -l`."
        )
    return entries[0][0]


def require_root_adb(serial: str) -> None:
    identity = run_adb(serial, "shell", "id").decode("utf-8", errors="replace")
    if "uid=0(root)" not in identity:
        raise RuntimeError(
            "ADB shell is not root. Use a supported, authorized `adb root` "
            "session; do not substitute `su -c` for binary streaming."
        )


def remote_integer(serial: str, path: str) -> int:
    output = run_adb(serial, "shell", "cat", path).decode("ascii").strip()
    try:
        return int(output)
    except ValueError as error:
        raise RuntimeError(f"Unexpected integer from device path {path}: {output!r}") from error


def check_device_layout(serial: str) -> None:
    actual_area = remote_integer(serial, "/sys/block/mmcblk0/size")
    if actual_area != EXPECTED_USER_AREA_SECTORS:
        raise RuntimeError(
            f"Unexpected eMMC user-area size: {actual_area} sectors; "
            f"expected {EXPECTED_USER_AREA_SECTORS}."
        )

    for _, block, expected_sectors in PARTITIONS:
        path = f"/sys/class/block/{block}/size"
        actual_sectors = remote_integer(serial, path)
        if actual_sectors != expected_sectors:
            raise RuntimeError(
                f"Unexpected size for {block}: {actual_sectors} sectors; "
                f"expected {expected_sectors}."
            )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def remote_sha256(serial: str, device_path: str) -> str:
    output = run_adb(serial, "shell", "sha256sum", f"/dev/block/{device_path}")
    fields = output.decode("ascii").split()
    if not fields or len(fields[0]) != 64:
        raise RuntimeError(f"Could not read a SHA-256 digest for {device_path}.")
    return fields[0]


def check_backup_directory() -> None:
    if BACKUP_DIR.is_symlink():
        raise RuntimeError(f"Refusing to use a symlink as the backup directory: {BACKUP_DIR}")
    relative_probe = "docs/hardware/backups/backup-ignore-check.img"
    ignored = subprocess.run(
        ["git", "check-ignore", "-q", relative_probe],
        cwd=REPO_ROOT,
        check=False,
    )
    if ignored.returncode != 0:
        raise RuntimeError(
            "The backup directory is not Git-ignored. Refusing to save firmware images."
        )


def check_no_existing_backup_files() -> None:
    existing = {path.name for path in BACKUP_DIR.glob("*.img")}
    if existing:
        raise RuntimeError(
            "Backup images already exist; refusing to overwrite. Run `verify` or "
            "move the existing backup aside before starting a new backup."
        )
    if any(BACKUP_DIR.glob("*.partial")):
        raise RuntimeError(
            "Partial backup files exist. Inspect and preserve them before retrying."
        )
    manifests = (
        "MANIFEST.csv",
        "MANIFEST.csv.partial",
        "SHA256SUMS",
        "SHA256SUMS.partial",
    )
    if any((BACKUP_DIR / name).exists() for name in manifests):
        raise RuntimeError(
            "A backup manifest already exists; refusing to overwrite existing data."
        )


def write_progress_manifests(records: list[dict[str, str]]) -> None:
    manifest_path = BACKUP_DIR / "MANIFEST.csv.partial"
    with manifest_path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=MANIFEST_FIELDS)
        writer.writeheader()
        writer.writerows(records)
        output.flush()
        os.fsync(output.fileno())

    sums_path = BACKUP_DIR / "SHA256SUMS.partial"
    with sums_path.open("w", encoding="ascii") as output:
        for record in records:
            output.write(f'{record["sha256"]}  {record["name"]}.img\n')
        output.flush()
        os.fsync(output.fileno())


def backup() -> None:
    serial = find_single_device()
    require_root_adb(serial)
    check_device_layout(serial)
    check_backup_directory()

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    check_no_existing_backup_files()
    required_bytes = sum(sectors * SECTOR_BYTES for _, _, sectors in PARTITIONS)
    if shutil.disk_usage(BACKUP_DIR).free < required_bytes + SPACE_RESERVE_BYTES:
        raise RuntimeError(
            f"Not enough host storage. Need {required_bytes} bytes plus a "
            f"{SPACE_RESERVE_BYTES}-byte reserve."
        )

    records: list[dict[str, str]] = []
    for name, block, sectors in PARTITIONS:
        device_path = f"/dev/block/{block}"
        expected_bytes = sectors * SECTOR_BYTES
        image = BACKUP_DIR / f"{name}.img"
        partial = BACKUP_DIR / f"{name}.img.partial"
        print(f"Reading {block}: {expected_bytes} bytes", flush=True)

        command = [
            "adb",
            "-s",
            serial,
            "exec-out",
            "dd",
            f"if={device_path}",
            f"bs={SECTOR_BYTES}",
            f"count={sectors}",
            "status=none",
        ]
        try:
            with partial.open("xb") as output:
                process = subprocess.Popen(
                    command,
                    cwd=REPO_ROOT,
                    stdout=output,
                    stderr=subprocess.PIPE,
                )
                stderr = process.communicate()[1].decode("utf-8", errors="replace")
                output.flush()
                os.fsync(output.fileno())

            actual_bytes = partial.stat().st_size
            if process.returncode != 0 or actual_bytes != expected_bytes:
                raise RuntimeError(
                    f"{block} transfer failed: exit={process.returncode}, "
                    f"bytes={actual_bytes}/{expected_bytes}; {stderr[-500:]}"
                )

            host_digest = sha256_file(partial)
            source_digest = remote_sha256(serial, block)
            if host_digest != source_digest:
                raise RuntimeError(
                    f"{block} SHA-256 mismatch: host={host_digest}, "
                    f"device={source_digest}."
                )
            if sha256_file(partial) != host_digest:
                raise RuntimeError(f"{block} host-file SHA-256 changed on reread.")

            os.replace(partial, image)
        except (OSError, RuntimeError):
            partial.unlink(missing_ok=True)
            raise

        records.append(
            {
                "name": name,
                "device": device_path,
                "sector_size_bytes": str(SECTOR_BYTES),
                "sectors": str(sectors),
                "bytes": str(expected_bytes),
                "sha256": host_digest,
            }
        )
        write_progress_manifests(records)
        print(f"  verified SHA-256 {host_digest}", flush=True)

    os.replace(BACKUP_DIR / "MANIFEST.csv.partial", BACKUP_DIR / "MANIFEST.csv")
    os.replace(BACKUP_DIR / "SHA256SUMS.partial", BACKUP_DIR / "SHA256SUMS")
    verify()


def verify() -> None:
    manifest_path = BACKUP_DIR / "MANIFEST.csv"
    sums_path = BACKUP_DIR / "SHA256SUMS"
    if not manifest_path.is_file() or not sums_path.is_file():
        raise RuntimeError(f"Backup manifests not found in {BACKUP_DIR}.")
    if any(BACKUP_DIR.glob("*.partial")):
        raise RuntimeError("Partial backup files exist; refusing to report success.")

    with manifest_path.open(newline="", encoding="utf-8") as source:
        reader = csv.DictReader(source)
        if tuple(reader.fieldnames or ()) != MANIFEST_FIELDS:
            raise RuntimeError("Unexpected manifest columns.")
        records = list(reader)

    if len(records) != len(PARTITIONS):
        raise RuntimeError(f"Expected {len(PARTITIONS)} manifest rows; got {len(records)}.")
    expected_images = {f"{name}.img" for name, _, _ in PARTITIONS}
    actual_images = {path.name for path in BACKUP_DIR.glob("*.img")}
    if actual_images != expected_images:
        raise RuntimeError("Backup image set does not match the approved partition list.")

    expected_sums = []
    total_bytes = 0
    for record, (name, block, sectors) in zip(records, PARTITIONS):
        expected_bytes = sectors * SECTOR_BYTES
        expected_fields = {
            "name": name,
            "device": f"/dev/block/{block}",
            "sector_size_bytes": str(SECTOR_BYTES),
            "sectors": str(sectors),
            "bytes": str(expected_bytes),
        }
        for field, expected in expected_fields.items():
            if record.get(field) != expected:
                raise RuntimeError(f"Manifest mismatch for {name}: {field}.")

        image = BACKUP_DIR / f"{name}.img"
        if image.stat().st_size != expected_bytes:
            raise RuntimeError(f"Wrong image size for {image.name}.")
        digest = sha256_file(image)
        if digest != record.get("sha256"):
            raise RuntimeError(f"SHA-256 mismatch for {image.name}.")
        expected_sums.append(f"{digest}  {image.name}\n")
        total_bytes += expected_bytes

    if sums_path.read_text(encoding="ascii") != "".join(expected_sums):
        raise RuntimeError("SHA256SUMS does not match MANIFEST.csv and the image files.")
    print(f"Verified {len(records)} images, {total_bytes} bytes, and all SHA-256 hashes.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("backup", help="read and verify the approved eMMC partitions")
    subparsers.add_parser("verify", help="verify the local images and their manifests")
    args = parser.parse_args()

    try:
        if args.command == "backup":
            backup()
        else:
            verify()
    except (OSError, RuntimeError, csv.Error) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

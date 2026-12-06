# Stock eMMC backup process

**Tested:** 2026-12-06 on one IK316Q-EMCP_V4.1 TV box running its Android system.
**Scope:** Read-only backup of named eMMC partitions `mmcblk0p1` through
`mmcblk0p16`, plus the eMMC hardware boot areas `mmcblk0boot0` and
`mmcblk0boot1`.

This is a record of the tested backup procedure, not a verified restore guide.
It does not establish that the saved images can be flashed back safely.

## What was and was not copied

The host-side utility is [scripts/backup_emmc.py](../scripts/backup_emmc.py).
It writes images and checksums to `docs/hardware/backups/`, which is deliberately
Git-ignored because the images contain proprietary firmware and may include
device-specific data.

The images were first captured with an inline Python host routine. The checked-in
utility preserves that tested partition list and direct root-ADB workflow, with
additional preflight checks and a separate verification command for future
reproduction.

The tested backup contains 18 images totaling 3,357,540,352 bytes. For each
image, the utility checks the sector count, exact byte length, device-side
SHA-256, and a second host-side read of the saved file. `MANIFEST.csv` records
the source device, sector size, sector count, byte length, and digest;
`SHA256SUMS` can be checked independently with the standard `sha256sum` tool.

The following were intentionally excluded:

- `mmcblk0p17` (`UDISK`, mounted as `/data`), to avoid copying user data.
- RPMB, which is a separate authenticated eMMC area.
- The whole user-area device as one image.

GPT metadata was captured separately after the partition backup. It includes
the protective MBR, primary GPT header and entries, secondary entries, and
secondary header. Both headers and both entry arrays pass CRC checks, and the
primary and secondary entry arrays match. These local metadata files are under
`docs/hardware/backups/gpt/`; their ranges and hashes are recorded in
`MANIFEST.txt` and `SHA256SUMS`. This is not a full eMMC image, and a credible
stock restore procedure still needs to be established before Phase 1 can be
considered complete.

## Prerequisites and safeguards

- A Linux host with Python 3.9 or newer, Git, and Android Platform Tools (`adb`).
- The box running its stock Android system and connected over a trusted ADB
  transport. Do not expose network ADB to an untrusted network.
- A build that supports `adb root`. A normal UID 2000 shell cannot read the
  eMMC block devices.
- At least 3,894,411,264 bytes (the expected image total plus a 512 MiB reserve)
  free on the host filesystem containing the repository.
- A matching board and eMMC layout. The script checks the reported eMMC and
  partition sizes before reading.

Do not run this against a different board or changed partition layout. Do not
use `su -c dd` for binary streaming: an initial test through that path produced
an invalid stream. The verified method uses root `adbd` and direct
`adb exec-out dd`; the script checks every image before accepting it.

## Reproducible steps

Run these commands from the project repository root.

1. Confirm the board under test and connect ADB. Check that the only attached
   device is the intended box and has state `device`:

   ```sh
   adb devices -l
   ```

2. Check the current shell identity:

   ```sh
   adb shell id
   ```

   A normal shell reports UID 2000 and is insufficient for the block-device
   reads.

3. If this Android build supports root ADB, request it:

   ```sh
   adb root
   ```

   The ADB daemon restarts and the connection may temporarily disappear. Wait
   for it to reconnect. If Android asks to authorize this host, accept only if
   it is the expected computer. Then confirm there is exactly one authorized
   device and the shell is root:

   ```sh
   adb devices -l
   adb shell id
   ```

   Continue only if `adb shell id` reports `uid=0(root)`. If the build rejects
   root ADB or authorization does not return, stop; do not change block-node
   permissions or substitute a different raw-read method.

4. Inspect the script's proposed actions without reading partitions:

   ```sh
   python3 scripts/backup_emmc.py --help
   ```

5. Start the backup:

   ```sh
   python3 scripts/backup_emmc.py backup
   ```

   It refuses to run unless one authorized root ADB device is attached, the
   eMMC and partition sizes match the recorded board, the destination is
   Git-ignored, and sufficient host storage is available. It also refuses to
   overwrite existing images or manifests. Each partition is streamed to a
   temporary host file, checked for exact size and matching device/host
   SHA-256, and then renamed to its final image name.

6. Verify the completed backup:

   ```sh
   python3 scripts/backup_emmc.py verify
   (
     cd docs/hardware/backups
     sha256sum -c SHA256SUMS
   )
   (
     cd docs/hardware/backups/gpt
     sha256sum -c SHA256SUMS
   )
   ```

   All checks must succeed. The main backup directory should contain 18 `.img`
   files, `MANIFEST.csv`, `SHA256SUMS`, and the `gpt/` subdirectory. That
   subdirectory should contain three metadata-range files, `MANIFEST.txt`, and
   `SHA256SUMS`. There should be no `.partial` files. The expected total size
   of the 18 partition images is 3,357,540,352 bytes.

7. Return ADB to non-root mode after verification:

   ```sh
   adb unroot
   ```

   Wait for reconnection and confirm `adb shell id` reports UID 2000. On this
   device, both `adb root` and `adb unroot` caused a temporary ADB timeout while
   the daemon restarted; the device reconnected after the host reauthorized it.

## Failure handling and recovery status

Stop if a size, transfer, or hash check fails. Do not use any image whose
manifest/hash verification failed. The utility never overwrites existing
images. If interrupted, preserve and inspect any `.partial` files and existing
verified images before deciding how to resume; do not delete the backup
directory wholesale.

All eMMC operations in this procedure are reads. No partition contents are
written, and no restore command is included. Keep the backup local and make an
additional protected copy outside the working repository if needed. Do not
force-add, commit, or publish `docs/hardware/backups/`.

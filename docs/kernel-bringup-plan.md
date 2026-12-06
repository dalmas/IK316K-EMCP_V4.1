# Linux kernel bring-up plan

**Status:** Phase 1 in progress; no Linux kernel has been built or tested on this
board.
**Target:** IK316Q-EMCP_V4.1.

## Goal

Reach a serial-console login with a Linux kernel on this board while preserving
the factory bootloader and leaving internal eMMC unchanged. Add hardware support
incrementally only after the basic boot is repeatable and recovery is available.

## Current baseline

- The PCB is marked `IK316Q-EMCP_V4.1`.
- The running device tree reports an Allwinner H616 platform; the processor data
  corresponds to four Cortex-A53 cores. The `K316-H` SoC top-mark has not been
  independently identified.
- The factory system uses Linux 4.9.170. The bootloader reports 1,024 MB DRAM,
  but the kernel's `MemTotal` value is anomalous.
- The eMMC user area is about 7.82 GB. The physical DRAM and eMMC part numbers
  remain unknown.
- The PMIC marking appears to be `AXP313A`; `AXP1530` may be an alternate vendor
  BSP name for the same part. An `axp2101` kernel warning remains unexplained.
- A Wi-Fi IC close-up appears to read `SV6256P`; the serial log reports an
  SSV6006C-family driver on SDIO. Exact firmware and upstream-kernel support are
  unverified.

See [initial hardware identification](hardware-identification.md) for evidence,
sanitized logs, photos, and external references.

## Phases and completion criteria

### 1. Preserve the stock system and establish recovery

- Record the complete serial boot log and the exact device/revision under test.
- Identify available recovery modes and the procedure for restoring the stock
  firmware.
- Inventory eMMC partitions and boot-related images using read-only methods.
- Save backups and their checksums under `docs/`; verify the backup files can be
  read and match their recorded sizes and hashes.
- Do not write to internal eMMC as part of this phase.

**Progress:** A read-only inventory now records the eMMC user-area capacity,
partition aliases, and all 17 named partition sizes. Root ADB was used for a
read-only backup of `mmcblk0p1` through `mmcblk0p16` and `mmcblk0boot0`/`boot1`.
The 18 images total 3,357,540,352 bytes; every image's size and device-side
SHA-256 matched, and `sha256sum -c` passed. `mmcblk0p17` (`UDISK`, mounted as
`/data`) and RPMB were excluded; the whole user area was not saved as one
image. GPT metadata was separately captured; both headers and entry arrays pass
CRC checks, and the primary and secondary entry arrays match. All images and
metadata remain local under the Git-ignored `docs/hardware/backups/` directory.
The reproducible steps and utility are documented in the
[stock eMMC backup process](emmc-backup-process.md) and
[backup script](../scripts/backup_emmc.py).

Read-only sysfs checks now provide the start sector for each of the 17 user-area
partitions. They are contiguous, with 73,728 sectors before the first partition
and 33 sectors after the last. The primary and secondary GPT metadata are
captured under `docs/hardware/backups/gpt/`, with GUID values omitted from
published logs. Android reports normal boot mode, and its fstab maps a recovery
partition. An authorized `adb reboot recovery` emitted the expected reboot
command on serial and restarted the Boot0/U-Boot chain. The user confirmed the
recovery menu appeared ([photo](hardware/20261206_152541.jpg)); it offers
update-from-ADB and update-from-SD options, among others, with `Reboot system
now` highlighted in the photo. The highlighted item was not activated. This
confirms a way to enter the recovery menu, but not a stock restore procedure.
A candidate Allwinner firmware archive is described in the
[hardware notes](hardware-identification.md#candidate-stock-firmware-archive).
Its README claims the exact board/CPU/Wi-Fi combination, but its internal
partition layout differs from the live GPT. The linked MediaFire page matches
the archive filename and size but publishes no checksum or authenticity
evidence, and no safe flashing procedure has been verified. It is not a
standard recovery OTA package.

ADB was returned to non-root mode after the backup. No eMMC writes were
performed. A credible stock restore procedure remains unverified, so Phase 1
is still in progress. The next recovery work is to confirm the archive's
provenance and intended flashing method and establish a safe restore procedure
without starting an update or wipe.

**Complete when:** backups, checksums, and a credible recovery procedure are
documented. If these cannot be established, stop before boot or storage changes.

### 2. Understand the boot chain and external boot options

- Record the bootloader version and inspect boot variables using read-only
  commands.
- Determine the expected kernel, DTB/DTBO, initramfs, and boot-image formats.
- Confirm whether the existing bootloader can load a test image from SD or USB
  without modifying eMMC.
- Export the live device tree, if accessible, and compare it with the boot log.
  Pay particular attention to memory, UART, MMC/SDIO, regulators, USB, and
  reserved-memory nodes.
- Confirm whether the bootloader can hand off to an AArch64 kernel. The stock
  system reports `armv8l`; that alone does not establish its handoff capability.

**Complete when:** the image format, console device, boot arguments, architecture,
and a non-eMMC test path are known. If external boot is unsupported or uncertain,
do not experiment by changing bootloader or eMMC contents.

### 3. Resolve board-specific hardware requirements

- Identify the DRAM package and type, and establish which stage initializes it.
- Inspect the live PMIC compatible and regulator configuration. Reconcile the
  `AXP313A` marking, `AXP1530` bootloader report, and `axp2101` warning before
  changing regulator settings.
- Record the SDIO device ID, driver binding, and required Wi-Fi firmware.
- Identify any remaining board-specific connections needed for boot, especially
  storage, serial console, USB, Ethernet, and display.

**Complete when:** a proposed board device tree is based on observed wiring and
verified configuration rather than a similar-looking board alone.

### 4. Build a minimal kernel and board device tree

- Choose a maintained upstream kernel version and record its release or commit.
  Use the upstream H616 device tree as a reference, not as a ready-made
  description of this TV box.
- Select the target architecture only after confirming the bootloader handoff.
- Build the kernel, DTB, and a minimal initramfs with serial-console support.
  Include only the drivers needed for boot and a shell initially: UART, clocks,
  pin control, interrupt controller, storage or initramfs, and regulators as
  required by the verified device tree.
- Package the image in the format expected by the existing bootloader.
- Save the kernel configuration, device-tree source, toolchain version, build
  command, and output hashes in the project documentation.

**Complete when:** the build is reproducible and the artifacts match the
bootloader's documented expectations.

### 5. Perform the first hardware boot

- Keep the factory bootloader and DRAM initialization unchanged.
- Boot from removable media only if Phase 2 confirms that path. Otherwise stop
  and document the limitation rather than trying unverified flash procedures.
- Use the serial console to capture the complete boot. Start with an initramfs
  or a read-only external root filesystem; do not write to internal eMMC.
- Check CPU count, memory map, console stability, and kernel error output.

**Complete when:** the kernel reaches a repeatable initramfs or shell on serial,
reports plausible CPU and memory values, and internal eMMC remains unchanged.

### 6. Enable and test hardware incrementally

For each device, change one relevant device-tree or kernel setting at a time,
record the test conditions, and save the output under `docs/`.

1. Validate memory and thermal reporting.
2. Test eMMC read-only, then USB and other storage interfaces.
3. Test Ethernet and Wi-Fi, including the correct driver and firmware for the
   identified SDIO device.
4. Test display/HDMI, audio, infrared, and other peripherals separately.
5. Only consider an installed root filesystem after external boot, backups, and
   recovery have all been verified.

**Complete when:** each claimed working device has a reproducible test and known
limitations are recorded.

## Safety gates

- Do not replace the bootloader or overwrite internal eMMC during initial
  bring-up.
- Do not apply regulator values or memory timings copied from another board
  without confirming they match this hardware.
- Stop if the observed board revision, component markings, or boot behavior
  differs from the documented baseline.
- Sanitize logs and photos for unique device identifiers before publishing them.

## Upstream references

- [Linux kernel Allwinner SoC documentation](https://docs.kernel.org/arch/arm/sunxi.html)
- [Upstream H616 device tree](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi)
- [Upstream AXP313A I2C driver match table](https://github.com/torvalds/linux/blob/master/drivers/mfd/axp20x-i2c.c)

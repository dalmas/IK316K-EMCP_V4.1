# Linux kernel bring-up plan

**Status:** Phase 1 remains in progress. The UART RAM-boot path is validated
with the stock kernel; no custom Linux kernel has been built or tested.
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
- Check whether U-Boot autoboot can be interrupted over UART. If an interactive
  prompt is available, inspect `version`, `bdinfo`, and `help` for serial
  transfer (`loady`/`loadx`) and kernel boot (`booti`/`bootm`) commands before
  attempting any image transfer.
- If supported, test loading a kernel, DTB, and minimal initramfs into verified
  free RAM and booting them without saving environment variables or writing
  eMMC. Keep the initramfs independent of eMMC to avoid incidental writes.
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

**Progress:** The user reached the U-Boot prompt and ran read-only command
checks. The console reports U-Boot 2018.05 and a zero-second autoboot countdown.
`bdinfo` reports 1 GiB DRAM at `0x40000000` and a 115200-bps console.
The command list includes `loady` (YMODEM), `loadx` (XMODEM), `loadb` (Kermit),
`fatload`, and `bootm`; `booti` and `iminfo` are not available. The version
output names an `arm-linux-gnueabi` toolchain, so the kernel image architecture
and `bootm` compatibility must be established before choosing a test image.
`bootcmd` is `run setargs_mmc boot_normal`; `bootargs`, `loadaddr`,
`kernel_addr_r`, `fdt_addr_r`, and `ramdisk_addr_r` were initially undefined.
The RAM-only test below used the stock kernel; no custom kernel has been built
or booted.

`boot_normal` reads the stock `boot` partition to `0x45000000` and invokes
`bootm` at that address. The saved 32 MiB `boot.img` is Android boot-header
version 2; it contains an AArch64 kernel (18,651,144 bytes), ramdisk (771,329
bytes), and DTB (122,579 bytes), with header load addresses `0x40080000`,
`0x43000000`, and `0x44000000`. The RAM-only test below also confirms that
`bootm` accepts a repacked Android v2 image with a custom initramfs.

The RAM-transfer test succeeded: U-Boot `loady 0x45000000` received the
256-byte test payload, and `crc32 0x45000000 0x100` returned `8f76eb07`,
matching the host checksum. The payload was not booted; no eMMC write or
persistent environment change was made.

Read-only `printenv setargs_mmc` shows that the script constructs `bootargs`
from environment values including `console`, `mmc_root`, and `init`; it also
includes device MAC-address variables. The script was not run, so no boot
arguments were set or changed.

The relevant read-only environment values are `console=ttyS0,115200`,
`mmc_root=/dev/mmcblk0p4`, `init=/init`, `cma=64M`,
`earlyprintk=sunxi-uart,0x05000000`, and `loglevel=4`. The live partition map
identifies `mmcblk0p4` as `super`, so it must not be used as a mounted root in
the eMMC-independent test.

The stock ramdisk contains only an Android `init` binary and its fstab, not a
generic shell. Its `init` is a statically linked 32-bit ARM Android executable,
so the stock ramdisk is not suitable for a minimal no-eMMC test.

The host-side test image is now prepared. Its standalone ARM EABI `/init`,
documented in [ram-only-init.S](../scripts/ram-only-init.S), writes a serial
marker and pauses without accessing storage. The Android v2 image reuses the
saved stock kernel and DTB unchanged and contains only this initramfs. It is
18,780,160 bytes (CRC32 `228FE8A9`, SHA-256
`3606a4f0ed299f863767f6ddfeea3600f5fd540f60f460e2e030b003c62a0fac`).
Re-unpacking confirmed the Android v2 header, safe command line, and unchanged
kernel/DTB hashes. The subsequent RAM transfer and CRC check are recorded below.

The 18,780,160-byte image was transferred to `0x45000000` using YMODEM.
U-Boot reported size `0x011e9000`; `crc32 0x45000000 0x11e9000` returned
`228fe8a9`, matching the host. The user set and verified volatile bootargs
without a `root=` argument, then ran `bootm 0x45000000`. The stock Linux 4.9.170
AArch64 kernel started and executed the custom `/init`, which printed
`IK316 RAM init reached; no eMMC mounts performed.` and paused as designed.
Kernel driver warnings appeared during device probing but did not prevent the
test init from running. The initramfs contains no mount or block-device calls;
no `saveenv` or eMMC write was performed.

**Phase 2 complete:** U-Boot YMODEM transfer, Android v2 image parsing,
AArch64 kernel handoff, serial console, boot arguments, and an eMMC-independent
RAM test path have been verified. This validates the boot path, not an upstream
or custom Linux kernel. Separately, the user reports booting Armbian from an SD
card using the procedure and image recorded in Phase 5. The RAM test init was
designed to pause without a shell; power-cycling exits that test.

**Next:** Continue with Phase 3 hardware research, especially DRAM, PMIC,
regulators, and Wi-Fi identification, before selecting and building a custom
kernel and board device tree. Phase 1 also remains open until a credible stock
restore procedure is established.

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
- The user reports a successful SD-card boot using the unofficial X96q image
  listed below. No evidence currently shows that this wrote to or left eMMC
  unchanged; do not describe the SD boot as eMMC-independent until mount and
  write behavior have been checked.
- Use the serial console to capture the complete boot. Start with an initramfs
  or a read-only external root filesystem; do not write to internal eMMC.
- Check CPU count, memory map, console stability, and kernel error output.

**Complete when:** the kernel reaches a repeatable initramfs or shell on serial,
reports plausible CPU and memory values, and internal eMMC remains unchanged.

**User-reported SD boot — 2026-12-12:** The user wrote
`Armbian-unofficial_24.11.0-trunk_X96q_bookworm_current_6.6.44_mate_desktop.img.xz`
from the [sicXnull armbian-build v24.8.0-trunk.425 release](https://github.com/sicXnull/armbian-build/releases/tag/v24.8.0-trunk.425)
to a microSD card using Armbian Imager 2.5.1
([Armbian Imager documentation](https://docs.armbian.com/getting-started/)).
The user reports the box booted from the card. The image is an unofficial
X96q-targeted build; this report does not independently confirm the SoC/DRAM
target, or whether the running system accessed eMMC. No image checksum or
serial boot log has been recorded. A user-provided photo shows the Armbian
desktop on the TV; the published
[cropped photo](hardware/20261208_armbian-desktop.png) excludes the room and
redacts the desktop account name.

Related community reference: the Armbian forum topic
[“Armbian for MXQ-Pro 5g 4k H313”](https://forum.armbian.com/topic/57447-armbian-for-mxq-pro-5g-4k-h313/).
The H313 wording in the topic title is not independent confirmation of this
board's SoC.

The desktop's X server initially failed with `AddScreen/ScreenInit failed`.
According to the user's supplied conversation transcript, the problem was
resolved by configuring Xorg to use the `modesetting` driver with
`AccelMethod` set to `none`, preferring HDMI mode `1920x1080`, and listing
`1920x1080` and `1280x720` as screen modes. This is a user-reported fix; the
exact resulting configuration file and Xorg log have not been captured.

**Follow-up evidence needed:** save the full SD-boot serial log, record
`uname -a`, `/etc/armbian-release`, and `/proc/device-tree/model` plus
`compatible`, and inspect `findmnt`/`lsblk` to establish which device provides
the root filesystem and whether any eMMC partitions are mounted. Record the
image SHA-256 if the compressed image is still available. Avoid flashing or
otherwise writing to eMMC.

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

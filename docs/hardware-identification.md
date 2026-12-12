# Initial hardware identification

## Evidence source

Initial identification is based on a serial boot capture from the IK316Q-EMCP_V4.1, recorded on 2026-12-05. The [sanitized transcript](hardware/serial-boot-2026-12-05.log) includes the boot output and read-only checks. MAC-formatted addresses are redacted; line endings are normalized, and undecodable serial bytes are represented as replacement characters or escaped control bytes. The underside photo's device identifier is masked in the [redacted photo](hardware/20261205_140602-redacted.jpg); its unredacted original remains local and is excluded from Git. Findings below are limited to what the bootloader and running system reported; they do not replace inspection of the physical board.

## Observed

| Area | Observation | Evidence |
| --- | --- | --- |
| PCB marking | The board silkscreen reads `IK316Q-EMCP_V4.1` and also shows `221024`. | [Front-side board photo](hardware/20261205_140555.jpg); [redacted underside photo](hardware/20261205_140602-redacted.jpg). |
| SoC | The live device tree identifies the platform as Allwinner H616; the photographed Allwinner chip is marked `K316-H` / `199BA 97R1`. The relationship between the device-tree identifier and chip top-mark is not confirmed. | Device-tree compatible strings: `allwinner,h616` and `arm,sun50iw9p1`; model string: `sun50iw9`; [SoC close-up](hardware/20261205_142125.jpg). |
| CPU | Four ARMv8 CPU cores are reported; the CPU implementer and part fields correspond to Cortex-A53 cores. | Four processor entries in `/proc/cpuinfo`; implementer `0x41`, part `0xd03`. |
| DRAM | The bootloader reports 1,024 MB of DRAM and a successful basic memory test. The kernel memory report is inconsistent and needs investigation. | `Actual DRAM SIZE =1024 M` and `DRAM simple test OK.`; `/proc/meminfo` reports an anomalous `MemTotal: 536870912 kB` alongside other values near 500,000 kB. |
| Boot chain | The vendor boot process loads `u-boot`, `monitor`, `dtbo`, and `dtb`; U-Boot 2018.05 reaches its autoboot prompt before starting the kernel. Its `boot_normal` environment reads the stock `boot` partition to RAM at `0x45000000`, then runs `bootm`. A YMODEM-loaded Android v2 test image also handed off to the stock AArch64 kernel and reached a custom RAM-only init. UART loaders (`loady`/`loadx`) and `bootm` are present; `booti` is not. | Boot-package entries, U-Boot banner, read-only checks, and RAM-only boot test in the [serial log](hardware/serial-boot-2026-12-05.log). |
| Kernel | The factory system boots Linux 4.9.170, built on 2024-09-06. | Linux version line in the kernel log. |
| Firmware identifiers | Android properties report board `exdroid`, device `titan-p1`, and model `TV BOX`. These are firmware labels, not a confirmed physical board revision. | `ro.product.board`, `ro.product.device`, and `ro.product.model`. |
| Recovery UI | A user-provided photo shows the Android recovery menu, with `Reboot system now` highlighted. The partially visible header includes `titan_p1/titan-p1`, `OP1A.191105.004`, and `userdebug/test-keys`; it is not a complete build fingerprint. | [Recovery screen photo](hardware/20261206_152541.jpg). |
| Running system | The serial console reaches an Android-style shell. `uname` reports `armv8l`. | `console:/ $` prompt, Android-style system directories, and `Linux localhost ... armv8l`. |
| SD-card Linux boot | The user reports booting an unofficial Armbian X96q desktop image from microSD. A user-provided, privacy-cropped TV photo shows the desktop. Exact running-device-tree identifiers and eMMC mount/write behavior have not yet been captured, so this is not evidence that eMMC remained untouched or that the image's nominal SoC target matches the board. | [Cropped Armbian desktop photo](hardware/20261208_armbian-desktop.png); image/procedure details in the [kernel bring-up plan](kernel-bringup-plan.md#5-perform-the-first-hardware-boot); serial log and image hash pending. |
| Storage | The eMMC user area is 15,269,888 512-byte sectors: 7,818,182,656 bytes (about 7.82 GB or 7.28 GiB). The 17 named user-area partitions and their sizes are inventoried below. | `cat /sys/block/mmcblk0/size` returned `15269888`; `/dev/block/by-name` also links to `mmcblk0boot0`, `mmcblk0boot1`, and `mmcblk0rpmb`. |
| Wi-Fi | The kernel binds an SSV6006C-family driver to an SDIO device. A board close-up appears to show `SV6256P`, a likely variant in the SSV6256 family. | `SSV6XXX_SDIO` and `SSV WLAN driver SSV6006C` messages; [Wi-Fi IC close-up](hardware/20261205_142526.jpg). A community driver source associates SSV6256 with the SSV6x5x/6006C family; this is consistent with, but does not prove, the identification or driver compatibility. |
| Power management | A close-up IC marking appears to read `AXP313A`. Linux developer discussion says AXP1530 is a name used by a vendor BSP for what is believed to be the same chip; treat this as a likely alias, not independent confirmation. | [Power-management IC close-up](hardware/20261205_142523.jpg); [AXP313A/AXP1530 discussion](https://lkml.iu.edu/hypermail/linux/kernel/2301.2/07528.html). |

## Read-only eMMC partition inventory

The following sizes come from `/sys/class/block/mmcblk0p*/size`, in 512-byte
sectors. Partition names are mapped from `/dev/block/by-name`.

| Partition | Alias | Start sector | 512-byte sectors | Approx. size |
| --- | --- | ---: | ---: | ---: |
| `mmcblk0p1` | `bootloader` | 73,728 | 65,536 | 32 MiB |
| `mmcblk0p2` | `env` | 139,264 | 32,768 | 16 MiB |
| `mmcblk0p3` | `boot` | 172,032 | 65,536 | 32 MiB |
| `mmcblk0p4` | `super` | 237,568 | 4,194,304 | 2,048 MiB |
| `mmcblk0p5` | `misc` | 4,431,872 | 32,768 | 16 MiB |
| `mmcblk0p6` | `recovery` | 4,464,640 | 65,536 | 32 MiB |
| `mmcblk0p7` | `cache` | 4,530,176 | 1,822,720 | 890 MiB |
| `mmcblk0p8` | `vbmeta` | 6,352,896 | 32,768 | 16 MiB |
| `mmcblk0p9` | `vbmeta_system` | 6,385,664 | 32,768 | 16 MiB |
| `mmcblk0p10` | `vbmeta_vendor` | 6,418,432 | 32,768 | 16 MiB |
| `mmcblk0p11` | `metadata` | 6,451,200 | 32,768 | 16 MiB |
| `mmcblk0p12` | `private` | 6,483,968 | 32,768 | 16 MiB |
| `mmcblk0p13` | `frp` | 6,516,736 | 1,024 | 0.5 MiB |
| `mmcblk0p14` | `empty` | 6,517,760 | 31,744 | 15.5 MiB |
| `mmcblk0p15` | `media_data` | 6,549,504 | 32,768 | 16 MiB |
| `mmcblk0p16` | `Reserve0` | 6,582,272 | 32,768 | 16 MiB |
| `mmcblk0p17` | `UDISK` | 6,615,040 | 8,654,815 | 4,225.98 MiB |

`/proc/partitions` reports sizes in 1-KiB blocks, while the sysfs values above
are 512-byte sectors; the start sectors above were read from each partition's
sysfs `start` attribute. The partitions are contiguous from `mmcblk0p1`
through `mmcblk0p17`. They leave 73,728 sectors before `mmcblk0p1` and 33
sectors after `mmcblk0p17` within the 15,269,888-sector user area. The raw
GPT metadata has since been captured separately: primary sectors 0-6
(protective MBR, primary header, and primary entry array), the secondary entry
array at sectors 15,269,855-15,269,859, and the secondary header at sector
15,269,887. Both GPT header CRCs and entry-array CRCs validate, and the primary
and secondary arrays match. The GPT describes 17 entries of 128 bytes and
usable LBAs 73,728-15,269,854. The captures and their hashes remain local in
the Git-ignored `docs/hardware/backups/gpt/` directory; unique disk and
partition GUID values are not reproduced here. This metadata backup does not
include partition contents or RPMB.

## Unresolved or conflicting evidence

- The device tree identifies the SoC platform as H616, and upstream Linux has H616 support, including four Cortex-A53 CPU nodes. This is SoC-level support, not confirmation of the physical silicon or complete support for this TV-box board. The `K316-H` / `199BA 97R1` top-mark has no reliable identification found so far.
- The kernel's `MemTotal` value is suspicious and conflicts with both the bootloader's 1,024 MB report and the other `/proc/meminfo` counters. Do not use it as the installed RAM capacity without further verification.
- The bootloader reports `PMU: AXP1530`; this may be an alternate name for the physically marked AXP313A, according to Linux developer discussion. The kernel's `axp2101-regulator` probe and configuration warning remain unexplained and may indicate an incorrect legacy driver or device-tree binding. Confirm the live device-tree compatible and regulator configuration before making changes.
- The available close-ups do not provide a reliable part number for the DRAM or eMMC packages. The eMMC capacity below comes from the read-only block-size check, not package-marking identification.
- The `SV6256P` marking and SSV6006C-family driver output appear consistent with community driver material, but the exact chip variant, firmware requirements, radio characteristics, and compatibility with an upstream kernel still need confirmation.
- U-Boot reports `No ethernet found`; this is not enough to conclude that the board has no Ethernet hardware.
- Reading `/proc/cmdline` was denied to the Android shell used for this capture.
- The Android fstab at `/vendor/etc/fstab.sun50iw9p1` has entries mapping the
  `boot`, `recovery`, `misc`, `super`, and `frp` aliases as eMMC devices.
  `ro.bootmode` reported `normal` before the recovery reboot. The fstab mapping
  alone does not establish how to enter recovery or how stock firmware can be
  restored.
- A user-authorized `adb reboot recovery` produced a serial message requesting
  recovery and a new Boot0/U-Boot startup. The bounded capture ended during
  boot, later serial listening was silent, and network ADB remained offline.
  A user-provided [photo of the recovery menu](hardware/20261206_152541.jpg)
  confirms it was visible, with `Reboot system now` highlighted. The header is
  partly cropped and should not be treated as a complete firmware identifier.
  Reported options include applying an update from ADB or SD card, wiping
  data/cache, entering fastboot or rescue, and rebooting or powering off. The
  highlighted item was not activated; no update, wipe, or flash was performed.
  This confirms an entry path to the recovery menu, not a working stock restore
  procedure. A candidate firmware archive is now available below, but its
  compatibility with recovery and a restore procedure remain unverified.
- Several peripheral and GPIO initialization warnings appear. They may reflect firmware/device-tree mismatches and do not by themselves prove that the corresponding hardware is absent or defective.

## Candidate stock firmware archive

The user provided a local copy at
`docs/hardware/roms/IK316Q-EMCP-V4.1-CPU-IK316-H-TRB.7z` and identified the
[MediaFire file page](https://www.mediafire.com/download/99m58bxysn0t7ce) as its
download origin. The page lists the same archive filename and a size of
445.07 MB, matching the local 466,690,047-byte file; it reports an upload date
of 2023-05-17. The page does not publish a cryptographic checksum, so this
metadata match does not establish authenticity. The firmware binary is kept
local and is not included in this repository.

The archive is 466,690,047 bytes, and its SHA-256 is
`151853fbaea23ec573639da3950842d944c55e94354b6ed2871c37996aaa1dc8`.
`7z t` passed for all three archive members. The embedded
`IK316Q-EMCP-V4.1-CPU-IK316-H-TRB.img` is 1,310,041,088 bytes and has an
Allwinner `IMAGEWTY` header; the archive also contains a board image and a short
README.

The README claims the firmware is specific to board `IK316Q-EMCP-V4.1`, CPU
`IK316-H`, and Wi-Fi `SV6256P`, matching the observed board marking, SoC
top-mark, and apparent Wi-Fi marking. The image's device tree identifies
`allwinner,h616` / `arm,sun50iw9p1`, consistent with the live system, and
contains an `x-powers,axp1530` compatible. However, the internal `sys_config`
labels the machine `evb`; no exact board identifier or SV6256 string was found
in the inspected image metadata. These findings make the archive a plausible
board-targeted candidate, not a verified restore image.

Its embedded GPT header and entry-array CRCs validate, but the layout does not
match this box: candidate partition starts are 40,960 sectors (20 MiB) earlier
than the live GPT, and candidate `UDISK` is only 16 sectors versus 8,654,815
sectors on the box. The candidate's `Reserve0` entry also starts one sector
after its GPT header's declared last usable LBA. Do not write this as a raw
whole-disk image. The `IMAGEWTY` container is not a standard Android recovery
OTA ZIP, so compatibility with recovery's ADB/SD update options is unverified.

The separate [EletrônicaBR listing](https://eletronicabr.com/files/file/49473-firmware-ik316q-emcp-v41-rev-41/)
is paywalled and currently describes a different download,
`IK316Q-EMCP-V4.1-CPU-IK316-H-ATV_MagnumSom.zip` (580.47 MB), rather than the
local `.7z`. Its page also gives a USB-flashing instruction to disconnect the
cable before completion. That instruction is untested and is not verified for
the MediaFire archive; interrupting a firmware write can leave the device
unbootable. No image has been flashed, and no restore procedure has been
established.

### Firmware sourcing context

The user reports that no official public firmware/support portal is available
for this board and describes it as a white-label OEM design that may be used in
TV boxes such as the MXQ Pro 4K 5G. The user also reports that online ROMs
typically come from technician dumps or factory production images shared with
distributors and later reposted on technical forums. This project's research
has not independently established the manufacturer, supply chain, use in other
retail models, or origin of this particular archive. The observed `exdroid` and
`titan-p1` firmware labels do not identify the manufacturer or prove a retail
model match. Treat community ROMs as unverified third-party firmware unless
their exact board compatibility, provenance, and recovery method can be
established.

## External references

- [Linux kernel Allwinner SoC documentation](https://docs.kernel.org/arch/arm/sunxi.html) lists H616 documentation. The [upstream H616 device tree](https://github.com/torvalds/linux/blob/master/arch/arm64/boot/dts/allwinner/sun50i-h616.dtsi) defines four Cortex-A53 cores and H616 peripherals. Neither source confirms this board's complete hardware configuration.
- The [X-Powers AXP313A product page and datasheet listing](https://www.lcsc.com/product-detail/C5365290.html) identifies the manufacturer and part number. A [2023 Linux mailing-list patch](https://lkml.iu.edu/hypermail/linux/kernel/2301.2/07528.html) describes AXP313A as an I2C PMIC with three DC/DC converters, three LDOs, and no battery-charging support, and notes that AXP1530 is the name used in the vendor BSP and was believed to refer to the same chip. The [upstream Linux I2C driver](https://github.com/torvalds/linux/blob/master/drivers/mfd/axp20x-i2c.c) includes the `x-powers,axp313a` compatible. These references do not validate the board's live regulator configuration.
- A [mirrored SV6256P datasheet](https://www.selenga.club/upload/grain.forum/6e4/6e49df5954d8df26fd84b9cb6971b7c1.pdf) describes an SDIO, dual-band 802.11a/b/g/n WLAN device. A [community driver project](https://github.com/eloirotava/ssv6x5x-wrapper) associates the SSV6256 with the SSV6x5x/6006C driver family. These are secondary/community sources, not confirmation that this board's exact chip and firmware work with mainline Linux.

## Next steps

The system properties, CPU and memory information, live device tree, partition names, eMMC size, board markings, and close-up component photos have now been collected; the full sanitized transcript is linked above. Next, inspect the live device-tree PMIC compatible and regulator rails, record the SDIO device ID and firmware name, and obtain sharper DRAM/eMMC markings. Compare those observations with the references above before choosing a board device tree or attempting to boot another kernel. Avoid sharing Wi-Fi MAC addresses or other unique identifiers when posting logs publicly.

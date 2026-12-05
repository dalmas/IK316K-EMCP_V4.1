# Initial hardware identification

## Evidence source

Initial identification is based on a serial boot capture from the IK316-EMCP_V4.1, recorded on 2026-12-05. The [sanitized transcript](hardware/serial-boot-2026-12-05.log) includes the boot output and read-only checks. MAC-formatted addresses are redacted; line endings are normalized, and undecodable serial bytes are represented as replacement characters or escaped control bytes. The underside photo's device identifier is masked in the [redacted photo](hardware/20261205_140602-redacted.jpg); its unredacted original remains local and is excluded from Git. Findings below are limited to what the bootloader and running system reported; they do not replace inspection of the physical board.

## Observed

| Area | Observation | Evidence |
| --- | --- | --- |
| PCB marking | The board silkscreen reads `IK316Q-EMCP_V4.1` and also shows `221024`. The printed `Q` differs from the project/device model string and needs confirmation. | [Front-side board photo](hardware/20261205_140555.jpg); [redacted underside photo](hardware/20261205_140602-redacted.jpg). |
| SoC | The live device tree identifies the platform as Allwinner H616; the photographed Allwinner chip is marked `K316-H` / `199BA 97R1`. The relationship between the device-tree identifier and chip top-mark is not confirmed. | Device-tree compatible strings: `allwinner,h616` and `arm,sun50iw9p1`; model string: `sun50iw9`; chip marking in the front-side photo. |
| CPU | Four ARMv8 CPU cores are reported; the CPU implementer and part fields correspond to Cortex-A53 cores. | Four processor entries in `/proc/cpuinfo`; implementer `0x41`, part `0xd03`. |
| DRAM | The bootloader reports 1,024 MB of DRAM and a successful basic memory test. The kernel memory report is inconsistent and needs investigation. | `Actual DRAM SIZE =1024 M` and `DRAM simple test OK.`; `/proc/meminfo` reports an anomalous `MemTotal: 536870912 kB` alongside other values near 500,000 kB. |
| Boot chain | The vendor boot process loads `u-boot`, `monitor`, `dtbo`, and `dtb`, then continues into a second-stage bootloader and the kernel. | Boot-package entries and `Jump to second Boot`; later output identifies BL3-1. |
| Kernel | The factory system boots Linux 4.9.170, built on 2024-09-06. | Linux version line in the kernel log. |
| Firmware identifiers | Android properties report board `exdroid`, device `titan-p1`, and model `TV BOX`. These are firmware labels, not a confirmed physical board revision. | `ro.product.board`, `ro.product.device`, and `ro.product.model`. |
| Running system | The serial console reaches an Android-style shell. `uname` reports `armv8l`. | `console:/ $` prompt, Android-style system directories, and `Linux localhost ... armv8l`. |
| Storage | The eMMC user area is 15,269,888 512-byte sectors: 7,818,182,656 bytes (about 7.82 GB or 7.28 GiB). | `cat /sys/block/mmcblk0/size` returned `15269888`; `/dev/block/by-name` also links to `mmcblk0boot0`, `mmcblk0boot1`, and `mmcblk0rpmb`. |
| Wi-Fi | The kernel binds an SSV6006C-family driver to an SDIO device. | `SSV6XXX_SDIO` and `SSV WLAN driver SSV6006C` messages. The physical module and antenna arrangement are unknown. |

## Unresolved or conflicting evidence

- The device-tree H616 compatible and photographed `K316-H` chip top-mark have not been independently reconciled against vendor documentation.
- The board silkscreen confirms revision `V4.1`, but its model string includes a `Q` (`IK316Q-EMCP_V4.1`) that is absent from the model string used elsewhere in this project. Confirm whether the `Q` is part of the official model.
- The kernel's `MemTotal` value is suspicious and conflicts with both the bootloader's 1,024 MB report and the other `/proc/meminfo` counters. Do not use it as the installed RAM capacity without further verification.
- The bootloader reports `PMU: AXP1530`, while the kernel logs an `axp2101-regulator` probe and configuration warning. Do not treat either as a confirmed power-management IC until the device tree and board markings are checked.
- U-Boot reports `No ethernet found`; this is not enough to conclude that the board has no Ethernet hardware.
- Reading `/proc/cmdline` was denied to the Android shell used for this capture.
- Several peripheral and GPIO initialization warnings appear. They may reflect firmware/device-tree mismatches and do not by themselves prove that the corresponding hardware is absent or defective.

## Next steps

The system properties, CPU and memory information, live device tree, partition names, eMMC size, and front-side board markings have now been collected; the full sanitized transcript is linked above. The next step is to resolve the `IK316Q` versus `IK316` model-name difference and identify the physical SoC and power-management IC from reliable markings or documentation. Avoid sharing Wi-Fi MAC addresses or other unique identifiers when posting logs publicly.

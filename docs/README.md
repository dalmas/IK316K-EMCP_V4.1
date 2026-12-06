# Project documentation

This directory is the home for the research and installation record for the IK316Q-EMCP_V4.1 TV box.

## Suggested documentation

Start with [Initial hardware identification](hardware-identification.md), then add focused pages for:

- **[Kernel bring-up plan](kernel-bringup-plan.md):** phased recovery, boot-chain, build, and hardware-test gates.
- **[Stock eMMC backup process](emmc-backup-process.md):** tested read-only backup scope, prerequisites, repeatable steps, and verification.
- **Linux support research:** boot chain, kernel and distribution support, device-specific limitations, and source links.
- **Installation log:** dated experiments with prerequisites, exact steps, observed results, and recovery notes.
- **Known issues:** confirmed limitations, workarounds, and unresolved questions.

Mark findings as confirmed, tested, or unverified, and include the device revision and test conditions where relevant. No Linux installation procedure has been tested yet.

Save serial captures, command output, and other project logs in this repository under `docs/`, organized by topic and date. Redact secrets and unique device identifiers before including logs, and describe any sanitization.

When a GitHub Pages blog is configured, link the published articles here or from the root README.

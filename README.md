# Linux on the IK316Q-EMCP_V4.1 TV Box

This project explores installing and running a Linux system on the IK316Q-EMCP_V4.1 TV box. It also documents the research and installation process so the work can be followed, checked, and shared through a GitHub-hosted blog.

## Project status

Initial hardware identification and a read-only stock eMMC backup are
documented. A RAM-only UART test reached a minimal initramfs using the factory
kernel, and the user reports booting an unofficial Armbian image from SD. The
backup images remain local and are intentionally excluded from Git. A verified
stock restore procedure and a custom-kernel boot have not been established;
Linux has not been installed to internal eMMC.

## Documentation

- [Project documentation](docs/README.md) — a guide to the research notes and installation log.
- [Stock eMMC backup process](docs/emmc-backup-process.md) — tested backup scope, steps, and verification.
- [Agent instructions](AGENT.md) — guidance for contributors and coding agents working in this repository.
- [GitHub configuration notes](.github/README.md) — the purpose of this repository's GitHub-specific directory.

## Goals

- Identify and document the TV box hardware and board revision.
- Research Linux support for its components and boot process.
- Record installation experiments, including prerequisites, results, and recovery notes.
- Publish useful, reproducible findings as a GitHub Pages blog when the content is ready.

## Contributing

When adding hardware or installation information, include sources and distinguish confirmed observations from assumptions. See [AGENT.md](AGENT.md) for documentation and safety guidelines.

# Attribution, Licensing & Brand Notice

## 1. Synology DSM Native Packaging (`liquidmonks/silo-synology`)
- **Author & Maintainer**: **Liquid Monks** (<https://liquidmonks.com> · <https://github.com/liquidmonks/silo-synology>)
- **License**: GNU Affero General Public License v3.0 or later (`AGPL-3.0-or-later`, see [`LICENSE`](./LICENSE))

All Synology DSM 7.2+ packaging engineering in this repository—including the container-free ELF/glibc relocation bundler (`relocate-bundle.py`, `Dockerfile.bundle`), unprivileged DSM lifecycle controller (`scripts/*`), DSM Main Menu & Firewall integration (`ui/*`, `conf/*`, `WIZARD_UIFILES/*`), DSM 7 Package Source server (`generate-package-source.py`), and unprivileged mock-DSM verification harness (`verify-mock-dsm.sh`)—is original work created and maintained by **Liquid Monks**.

---

## 2. Upstream Silo Server Software & Trademarks
- **Upstream Project**: [Silo-Server/silo-server](https://github.com/Silo-Server/silo-server) (<https://siloserver.org>)
- **License**: `AGPL-3.0-or-later` with Platform Library Exception (see [`LICENSE`](./LICENSE), [`PLATFORM-EXCEPTION.md`](./PLATFORM-EXCEPTION.md), and [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md))

By default (`SILO_BUILD_SOURCE=official`), this `.spk` builder packages the **official, unmodified upstream Silo Server release binary** alongside private Unix-socket PostgreSQL 18 + `pgvector`, `libvips`, and `jellyfin-ffmpeg`, preserving all upstream license and third-party notices intact inside `/var/packages/silo/target/`.

*Silo* and *Silo Server* are trademarks of **Silo Media L.L.C.** This repository is an independent native Synology DSM `.spk` packaging project built and maintained by **Liquid Monks** to run Silo Server natively on Synology NAS hardware without Docker or Container Manager; it is not operated by Silo Media L.L.C. Custom Synology package icons included in this repository are original artwork created for DSM Package Center integration and do not include proprietary upstream brand-asset files.

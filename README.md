# Silo for Synology DSM — Native Standalone `.spk` Package

**100% standalone, container-free native Synology DSM 7.2+ package (`.spk`)** for [Silo Server](https://github.com/Silo-Server/silo-server), built and maintained by **[Liquid Monks](https://liquidmonks.com)**.

Install and run Silo directly from **Synology Package Center** and launch it from your **DSM Main Menu**—with **zero Docker / Container Manager required**, **zero `root` privileges**, and **zero command-line setup**.

---

## Why Native `.spk` Instead of Docker?

| Capability | Docker / Compose Setup | `silo-synology` Native `.spk` |
| :--- | :--- | :--- |
| **Container Manager Required** | Yes (+ root Docker daemon) | **No — 100% standalone native DSM package** |
| **Execution Privilege** | Typically `root` / UID mapping | **Strictly unprivileged DSM `package` user (`silo`)** |
| **Database Setup** | External Postgres + `pgvector` container | **Bundled PostgreSQL 18 + `pgvector` on private `0700` Unix socket** |
| **DSM Port `5432` Conflict** | Risk of port collision | **Zero TCP ports used by Postgres (`listen_addresses = ''`)** |
| **Media Folder Permissions** | Manual UID/GID & ACL edits | **Automatic read-only grant via DSM Install Wizard (`data-share`)** |
| **RAM Footprint on Consumer NAS** | Multi-container overhead | **Lean single-stack defaults (Redis & Meilisearch off by default)** |
| **DSM Desktop Integration** | None (manual IP:port bookmark) | **Native Silo icon in DSM Main Menu & Firewall service profile** |

---

## Architecture

```mermaid
flowchart LR
    DSM["DSM 7.2+ Main Menu & Package Center"] -->|"ui/config + port-config (8090 / custom)"| SILO["/var/packages/silo/target/bin/silo (Official Silo + Embedded React 19 UI)"]
    SILO -->|"0700 Unix Socket (/var/packages/silo/var/run)"| PG["Bundled PostgreSQL 18 + pgvector (Unprivileged 'silo' User)"]
    SILO -->|"VA-API / QSV or CPU"| FFMPEG["Bundled Relocatable Jellyfin-FFmpeg 8.1.3 + libvips"]
    SILO -->|"DSM data-share Read-Only ACL"| MEDIA["NAS Media Shared Folder (e.g. /volume1/media)"]
    PG --> PGDATA["/var/packages/silo/var/pgdata (Preserved Across Upgrades)"]
```

### Supported Synology NAS Platforms (`DSM 7.2-64570` and newer)
- **`x86_64` (Intel & AMD Plus / Value / xs+ Series)**: `v1000` (`DS1621+`, `DS1821+`, `RS1221+`), `r1000` (`DS923+`, `DS1522+`, `DS723+`), `geminilake` (`DS920+`, `DS423+`, `DS224+`), `apollolake` (`DS918+`, `DS1019+`), `epyc7002` (`SA6400`), `denverton`, `broadwell`, `broadwellnk`, `avoton`, `braswell`, `purley`, `grantley`, `kvmx64`.
- **`armv8` (64-bit ARM Series)**: `rtd1296`, `rtd1619b`, `armada37xx`, `aarch64`.

---

## Installation on Synology DSM 7.2+

### Option A — Manual `.spk` Install in Package Center
1. Download the latest `silo-<version>-x86_64.spk` (and optional `.sha256` checksum) from [**Releases**](https://github.com/liquidmonks/silo-synology/releases).
2. Open **DSM → Package Center → Manual Install** (top right) and upload the `.spk` file.
3. In the install wizard:
   - Enter your **Media Shared Folder** name (for example `media` or `video`, without `/volume1/`). DSM automatically grants read-only access to the confined `silo` package user.
   - Confirm your **Web UI HTTP Port** (defaults to `8090`; if `8090` is already in use, choose any free port such as `18090`).
   - Leave Jellyfin (`8096`) and Audiobookshelf (`13378`) compatibility listeners unchecked if you already run Jellyfin or Audiobookshelf on the same NAS (you can enable them anytime inside Silo Admin Settings).
4. Click **Done**, then open **Silo** directly from the **DSM Main Menu**!

### Option B — 1-URL Synology Package Source
When hosting your own or public DSM 7 Package Source feed generated via `generate-package-source.py`:
1. Open **DSM → Package Center → Settings → Package Sources → Add**.
2. Enter Name `Liquid Monks` and Location `https://<your-package-source-host>/`.
3. Browse to the **Community** tab in Package Center and click **Install** on **Silo**.

---

## Building & Verifying From This Repository

Requirements on any Linux build host: `bash`, `python3`, `tar`, `gzip`, and `docker` (used strictly at build time—never on the target NAS).

```bash
# 1. Build deterministic x86_64 .spk (packages official unmodified upstream Silo binary)
SILO_SPK_VERSION=0.1.0-1 SILO_SPK_ARCH=x86_64 ./build-spk.sh

# Optional: compile Silo + React 19 UI from upstream Git source instead
SILO_SPK_VERSION=0.1.0-1 SILO_SPK_ARCH=x86_64 SILO_BUILD_SOURCE=source ./build-spk.sh

# 2. Run the 7-gate unprivileged DSM 7.2+ lifecycle verification suite
#    (executes inside a bare musl Alpine container with ZERO host glibc and ZERO root)
./verify-mock-dsm.sh ./dist/silo-0.1.0-1-x86_64.spk
```

The 7-gate verification suite automatically tests:
1. Unprivileged `preinst` & `postinst` (`uid=105421`, `SECRET_KEY` generation, offline `initdb`).
2. Bundled `jellyfin-ffmpeg` & `ffprobe` execution without host libraries.
3. Private `0700` Unix-socket PostgreSQL 18 startup + `silo` database creation + all 770+ Goose migrations.
4. Live `/api/v1/health` JSON response, embedded React 19 Web UI HTML, and active `pgvector` extension.
5. Zero-data-loss upgrade persistence (`preupgrade` → `postupgrade` → `start`, preserving `SECRET_KEY`, `pgdata`, and custom DSM Main Menu port).
6. Graceful daemon & database shutdown (`status` exit code `3`).
7. Clean `preuninst` & `postuninst` while leaving media shared folders 100% untouched.

---

## Credits & License

- **Synology DSM Native Packaging & Relocation Tooling**: Built and maintained by **[Liquid Monks](https://liquidmonks.com)** (`https://github.com/liquidmonks/silo-synology`), licensed under **GNU AGPLv3** ([`LICENSE`](./LICENSE)).
- **Silo Server**: Created by **[Silo Media L.L.C.](https://siloserver.org)** and contributors ([`Silo-Server/silo-server`](https://github.com/Silo-Server/silo-server)), licensed under **GNU AGPLv3** with Platform Library Exception ([`PLATFORM-EXCEPTION.md`](./PLATFORM-EXCEPTION.md), [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)). See [`PACKAGING_NOTICE.md`](./PACKAGING_NOTICE.md) for full attribution and trademark details.

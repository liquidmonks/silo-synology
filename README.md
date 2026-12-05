# Silo for Synology DSM — Native Package Center App (`.spk`)

[![Release SPK](https://github.com/liquidmonks/silo-synology/actions/workflows/release-spk.yml/badge.svg)](https://github.com/liquidmonks/silo-synology/actions/workflows/release-spk.yml)
[![Latest Release](https://img.shields.io/github/v/release/liquidmonks/silo-synology?color=0ea5e9&label=latest%20spk)](https://github.com/liquidmonks/silo-synology/releases/latest)
[![Synology DSM](https://img.shields.io/badge/Synology%20DSM-7.2%2B-2563eb)](https://silo-synology-packages.vercel.app)
[![Architectures](https://img.shields.io/badge/arch-x86__64%20%7C%20armv8-10b981)](https://github.com/liquidmonks/silo-synology/releases/latest)
[![License: AGPL-3.0](https://img.shields.io/badge/license-AGPL--3.0-blue.svg)](./LICENSE)

**100% standalone, container-free, auto-updating native Synology DSM 7.2+ package (`.spk`)** for [Silo Server](https://github.com/Silo-Server/silo-server), built and maintained by **[Liquid Monks](https://liquidmonks.com)**.

Designed so Synology NAS owners can search, install, launch, and **auto-update** **Silo** directly inside **Synology Package Center** alongside apps like **Plex** and **Emby**—without installing Docker / Container Manager, managing multi-container Compose stacks, or running commands over SSH.

---

## Synology DSM Package Center & Native Runtime Preview

### 1. Searchable Directly in Synology Package Center (Alongside Plex & Emby)
![Silo in Synology DSM 7.2+ Package Center Search](./docs/screenshots/package-center-search.png)

### 2. Package Details, Liquid Monks Attribution & Unattended Auto-Update
![Silo Package Details and Auto-Update in Synology Package Center](./docs/screenshots/package-center-details.png)

### 3. Live Native Silo Web UI (Zero Docker, Bundled Unix-Socket PostgreSQL 18 + `pgvector`)
![Live Silo Server First-Run Setup Running Natively from SPK](./docs/screenshots/silo-native-live.png)

---

## Why a Native Synology App Instead of Docker?

| Capability | Typical Container Setup (e.g. Docker / Compose) | `silo-synology` Native DSM `.spk` |
| :--- | :--- | :--- |
| **Container Manager / Docker** | Required (+ root Docker daemon) | **Not needed — 100% standalone native DSM app** |
| **Package Center Search & Install** | Manual YAML / terminal / Portainer setup | **1-click Package Center wizard (just like Plex & Emby)** |
| **Automatic Updates** | Manual `docker pull` or external Watchtower | **Native DSM Package Center Auto-Update (`silent_upgrade="yes"`, `qupgrade=true`)** |
| **Execution Privilege** | Typically `root` or manual PUID/PGID mapping | **Strictly unprivileged DSM `package` user (`silo`)** |
| **Database & Vector Search** | Separate Postgres + `pgvector` container | **Bundled PostgreSQL 18 + `pgvector` on private `0700` Unix socket** |
| **DSM Port `5432` Safety** | Risk of port collision | **Zero TCP ports used by Postgres (`listen_addresses = ''`)** |
| **Media Folder Permissions** | Manual UID/GID & ACL edits | **Automatic read-only grant via DSM Install Wizard (`data-share`)** |
| **DSM Main Menu Integration** | None (manual `IP:port` bookmark) | **Native Silo app icon in DSM Main Menu & Firewall service profile** |

---

## Architecture

```mermaid
flowchart LR
    DSM["DSM 7.2+ Package Center & Main Menu"] -->|"Search, Install, Auto-Update & Launch"| SILO["/var/packages/silo/target/bin/silo (Official Silo + Embedded React 19 UI)"]
    SILO -->|"0700 Unix Socket (/var/packages/silo/var/run)"| PG["Bundled PostgreSQL 18 + pgvector (Unprivileged 'silo' User)"]
    SILO -->|"VA-API / QSV or CPU"| FFMPEG["Bundled Relocatable Jellyfin-FFmpeg + libvips"]
    SILO -->|"DSM data-share Read-Only ACL"| MEDIA["NAS Media Shared Folder (e.g. /volume1/media)"]
    PG --> PGDATA["/var/packages/silo/var/pgdata (Preserved Across Auto-Updates)"]
```

### Supported Synology NAS Platforms (`DSM 7.2-64570` and newer)
- **`x86_64` (Intel & AMD Plus / Value / xs+ Series)**: `v1000` (`DS1621+`, `DS1821+`, `RS1221+`), `r1000` (`DS923+`, `DS1522+`, `DS723+`), `geminilake` (`DS920+`, `DS423+`, `DS224+`), `apollolake` (`DS918+`, `DS1019+`), `epyc7002` (`SA6400`), `denverton`, `broadwell`, `broadwellnk`, `avoton`, `braswell`, `purley`, `grantley`, `kvmx64`.
- **`armv8` (64-bit ARM Series)**: `rtd1296` (`DS220j`, `DS420j`, `DS218`), `rtd1619b` (`DS223`, `DS223j`, `DS423`, `DS124`), `armada37xx`, `aarch64`.

---

## Installation & Automatic Updates on Synology DSM 7.2+

### Option A — Package Center Repository (Searchable + Auto-Updates)
Add the live Liquid Monks HTTPS Package Source once in DSM to search, install, and auto-update Silo natively inside Package Center:
1. Open **DSM → Package Center → Settings → Package Sources → Add** and enter:
   - **Name**: `Liquid Monks`
   - **Location**: `https://silo-synology-packages.vercel.app`
   *(You can also self-host the same stateless feed handler using [`package-source-worker/`](./package-source-worker).)*
2. Search **`Silo`** directly inside **Package Center** and click **Install**.
3. Check **Enable auto-update** on Silo in Package Center. Whenever a new Silo release is published, GitHub Actions ([`upstream-auto-update.yml`](./.github/workflows/upstream-auto-update.yml) & [`release-spk.yml`](./.github/workflows/release-spk.yml)) automatically builds, 7-gate-verifies, and publishes the updated `.spk` + `packages-dsm7.json` feed, and DSM upgrades Silo in place while preserving your database, encryption keys, shared-folder permissions, and custom port.

### Option B — Direct `.spk` Install in Package Center
1. Download the latest `silo-<version>-x86_64.spk` or `silo-<version>-armv8.spk` from [**Releases**](https://github.com/liquidmonks/silo-synology/releases/latest).
2. Open **DSM → Package Center → Manual Install** (top right) and select the `.spk` file.
3. In the 1-step install wizard:
   - Enter your **Media Shared Folder** name (for example `media` or `video`, without `/volume1/`). DSM automatically grants read-only access to the confined `silo` package account.
   - Confirm your **Web UI HTTP Port** (defaults to `8090`; if `8090` is already in use, pick any free port such as `18090`).
   - Leave Jellyfin (`8096`) and Audiobookshelf (`13378`) compatibility listeners unchecked if you already run Jellyfin or Audiobookshelf on the same NAS (you can toggle them anytime inside Silo Admin Settings).
4. Click **Done**, then launch **Silo** directly from your **DSM Main Menu**.

### Streaming Personal Videos & Synology Drive Folders
Silo plays any on-disk `.mp4`, `.mov`, `.mkv`, or camera/family video stored on your NAS (with direct play, remux, or hardware-accelerated transcoding, and strictly read-only access so your originals are never altered or deleted):
- **Synology Drive Team Folders** (e.g., `/volume1/video` or `/volume1/FamilyVideos`): Enter that shared folder name during installation (or grant `Read only` to **`silo`** under **Control Panel → Shared Folder → Edit → Permissions → System internal user**), then add that folder as a library in Silo.
- **Synology Drive Personal "My Drive"** (`/volume1/homes/<username>/Drive/...`): In **Control Panel → Shared Folder → `homes` → Edit → Permissions**, switch the dropdown from *Local users* to **`System internal user`**, check **`Read only`** for **`silo`**, and point a Silo library at `/volume1/homes/<username>/Drive/Videos` (ensure subfolders inherit read/traverse permission).
- **Keeping Personal Videos Unmatched**: Because home videos aren't listed on TMDB/TVDB, disable online metadata providers on your personal-videos library (or mark items **Ignore unmatched** in Silo's Library Admin) so Silo keeps them playable with their local titles, chapter thumbnails, and real-time folder monitoring whenever Synology Drive syncs new videos.

---

## Building & Verifying From Source

Requirements on any Linux build host: `bash`, `python3`, `tar`, `gzip`, and `docker` (used strictly at build time—never on the target NAS).

```bash
# 1. Build deterministic x86_64 or armv8 .spk (packages official unmodified upstream Silo binary)
SILO_SPK_VERSION=0.1.0-2 SILO_SPK_ARCH=x86_64 ./build-spk.sh

# Optional: compile Silo + React 19 UI from upstream Git source instead
SILO_SPK_VERSION=0.1.0-2 SILO_SPK_ARCH=x86_64 SILO_BUILD_SOURCE=source ./build-spk.sh

# 2. Run the 7-gate unprivileged DSM 7.2+ lifecycle verification suite
#    (executes inside a bare musl Alpine container with ZERO host glibc and ZERO root)
./verify-mock-dsm.sh ./dist/silo-0.1.0-2-x86_64.spk
```

The 7-gate verification suite automatically tests:
1. Unprivileged `preinst` & `postinst` (`uid=105421`, `SECRET_KEY` generation, offline `initdb`).
2. Bundled `jellyfin-ffmpeg` & `ffprobe` execution without host libraries.
3. Private `0700` Unix-socket PostgreSQL 18 startup + `silo` database creation + all 770+ Goose migrations.
4. Live `/api/v1/health` JSON response, embedded React 19 Web UI HTML, and active `pgvector` extension.
5. **Unattended silent auto-upgrade persistence** (`preupgrade` → `postinst` → `postupgrade` → `start` with zero wizard prompts, preserving `SECRET_KEY`, `pgdata`, and custom DSM Main Menu port).
6. Graceful daemon & database shutdown (`status` exit code `3`).
7. Clean `preuninst` & `postuninst` while leaving media shared folders 100% untouched.

---

## Credits & License

- **Synology DSM Native Packaging, Auto-Update Feed & Relocation Tooling**: Built and maintained by **[Liquid Monks](https://liquidmonks.com)** (`https://github.com/liquidmonks/silo-synology`), licensed under **GNU AGPLv3** ([`LICENSE`](./LICENSE)).
- **Silo Server**: Created by **[Silo Media L.L.C.](https://siloserver.org)** and contributors ([`Silo-Server/silo-server`](https://github.com/Silo-Server/silo-server)), licensed under **GNU AGPLv3** with Platform Library Exception ([`PLATFORM-EXCEPTION.md`](./PLATFORM-EXCEPTION.md), [`THIRD_PARTY_NOTICES.md`](./THIRD_PARTY_NOTICES.md)). See [`PACKAGING_NOTICE.md`](./PACKAGING_NOTICE.md) for full attribution and trademark details.

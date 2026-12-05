# Official Synology Package Center Submission & Verification Dossier

This guide covers everything required to publish **Silo (`com.liquidmonks.silo`)** with full developer credit to **Liquid Monks** across:
1. **Synology Official Package Center** (`https://www.synology.com/en-global/support/developer#apply`)
2. **SynoCommunity Directory** (`https://packages.synocommunity.com`)
3. **Direct 1-URL DSM Package Source & GitHub Releases**

---

## 1. Upstream Open-Source License & Trademark Checklist (Before Official Store Listing)

1. **Source Code License (`AGPL-3.0-or-later`) — 100% Satisfied**:
   - Upstream Silo Server is licensed under `AGPL-3.0-or-later` + `PLATFORM-EXCEPTION.md`.
   - `build-spk.sh` embeds `LICENSE`, `THIRD_PARTY_NOTICES.md`, `PLATFORM-EXCEPTION.md`, and `PACKAGING_NOTICE.md` inside every `.spk`, and this public repository provides complete, reproducible build scripts.
2. **Brand Courtesy Clearance (`trademark@siloserver.org`)**:
   - Upstream's `TRADEMARK.md` explicitly permits naming this repository `silo-synology` and redistributing unmodified official Silo builds (`SILO_BUILD_SOURCE=official`).
   - For listing in an **official app store** (such as Synology's built-in Package Center) under the display name `"Silo"`, `TRADEMARK.md` asks for quick written permission from `trademark@siloserver.org` (noting: *"We answer quickly and usually say yes. The goal of this policy is only to prevent user confusion and unauthorized 'official-looking' releases"*).
   - **Ready-to-Send Courtesy Email (`trademark@siloserver.org`)**:
     > **Subject**: Written permission to list unmodified Silo native Synology DSM `.spk` in Synology Package Center (Liquid Monks)
     >
     > Hi Silo team,
     >
     > We built an open-source, 100% container-free native Synology DSM 7.2+ `.spk` package (`https://github.com/liquidmonks/silo-synology`, `AGPL-3.0`) that lets Synology NAS owners install and run **unmodified official Silo Server releases** directly from Synology Package Center as an unprivileged DSM package (bundling private Unix-socket PostgreSQL 18 + `pgvector`, `libvips`, and `jellyfin-ffmpeg`, with custom DSM package icons and all upstream notices intact).
     >
     > Per `TRADEMARK.md`, may we have your written permission to submit this unmodified Silo package to Synology's Package Center directory (and SynoCommunity) under the **Silo** name and official unmodified Silo icon—clearly attributed as *"Community-maintained native Synology DSM package by Liquid Monks for Silo Server (not operated by Silo Media L.L.C.)"*? We'd also be glad to link or contribute the packaging upstream if helpful!

---

## 2. Synology Appendix C (20-Point DSM 7.2+ Verification Mapping)

| # | Synology Verification Requirement | How `silo-synology` Complies |
| :--- | :--- | :--- |
| 1 | `conf/privilege` uses `"run-as": "package"` (no `root`) | `conf/privilege` is strictly `{"defaults": {"run-as": "package"}}`. |
| 2 | Zero network downloads (`apt`/`curl`/`docker pull`) during install | 100% offline `package.tgz`; all binaries, libs, locales & extensions bundled. |
| 3 | Valid `INFO` metadata (`os_min_ver="7.2-64570"`, `checksum`, `arch`) | Generated deterministically by `INFO.sh` + verified MD5 of `package.tgz`. |
| 4 | Package icons (`72x72` `PACKAGE_ICON.PNG`, `256x256` `PACKAGE_ICON_256.PNG`, `512x512` portal asset) | Included at root + multi-size `16..256` icons in `ui/images/`. |
| 5 | DSM Main Menu / Desktop entry (`dsmuidir="ui"`, `dsmappname`) | `ui/config` registers `com.liquidmonks.silo` for DSM Main Menu launch. |
| 6 | Port conflict & firewall declaration (`port-config`) | `conf/resource` + `ui/silo.sc` declares `8090/tcp` cleanly; wizard allows custom port. |
| 7 | Shared folder access via `data-share` (no manual root `chown`) | `conf/resource` requests read-only (`ro`) ACL on `{{pkgwizard_media_share}}`. |
| 8 | Writable runtime state confined to `SYNOPKG_PKGVAR` / `SYNOPKG_PKGTMP` | All DB, `.env`, logs, plugins & transcodes stay inside `/var/packages/silo/{var,tmp}`. |
| 9 | Zero collision with DSM internal PostgreSQL (`:5432`) | Bundled Postgres 18 binds strictly to `0700` Unix socket (`listen_addresses = ''`). |
| 10 | Host shell safety (zero global `LD_LIBRARY_PATH` pollution) | `silo.bin` uses `ld-linux --inhibit-cache`; C binaries use `DT_RPATH`. |
| 11 | Clean `start` / `stop` / `status` exit codes (`0` running, `3` stopped) | Verified in Gate 3 & Gate 6 of `verify-mock-dsm.sh`. |
| 12 | Unattended Package Center Auto-Update (`silent_upgrade="yes"`, `qupgrade=true`) | `conf/resource` sets `"once": true` on `data-share`; licenses live in `package.tgz`; verified in Gate 5. |
| 13 | Uninstall leaves zero orphan processes, sockets, or user media deletions | Verified in Gate 7 (`preuninst` → `postuninst`). |

---

## 3. Synology Portal Submission Notes & One-Way Pricing Rule

When submitting at <https://www.synology.com/en-global/support/developer#apply>:
- **Developer / Publisher Credit**: `Liquid Monks` (`https://liquidmonks.com` / `https://github.com/liquidmonks/silo-synology`)
- **One-Way Pricing Rule**: Synology enforces a permanent one-way rule—a package published as **Free** in Official Package Center can **never** later convert to Paid (whereas a Paid package can later convert to Free). Note that upstream Silo is `AGPL-3.0`, so source code must always remain freely available alongside any binary distribution.
- **QA Test Scenario Manual (for Synology Reviewers)**:
  1. Upload `silo-0.1.0-1-x86_64.spk` in **Package Center → Manual Install**.
  2. Enter an existing media shared folder name (e.g., `media` containing a sample `.mp4` or `.mkv` video) and HTTP port `8090`.
  3. Open **DSM Main Menu → Silo**, create the initial admin account on first launch, add `/volume1/media` as a Movie/Series library, trigger Scan, and play back the sample video in the browser.
  4. Re-upload the `.spk` to verify clean upgrade persistence, then click **Stop → Uninstall** in Package Center to verify clean removal.

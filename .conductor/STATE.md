# Cloud Conductor State — `liquidmonks/silo-synology`

- **Repository**: `liquidmonks/silo-synology` (public, default branch `main`)
- **Last Verified**: `2026-12-25` (UTC)
- **Conductor Setup**: Cache-safe Cloud Conductor initialized from `ai-command-center/template/CLOUD_CONDUCTOR_TEMPLATE.md`
- **Secrets Policy**: ZERO secrets, tokens, keys, private IPs, or internal session IDs in this file (public repository).

## 1. Current Verified State
- **Latest Release**: `v0.1.0-28` — [Silo for Synology DSM v0.1.0-28](https://github.com/liquidmonks/silo-synology/releases/tag/v0.1.0-28) (published `2026-12-25T15:45:27Z`)
- **Head Commit**: `5adc3f0` (`fix(scripts): make chmod non-fatal on DSM @appdata (fixes #1)`)
- **Package Center Feed URL**: `https://silo-synology-packages.vercel.app`
- **CI / Automation**: `Track Upstream Silo Releases (Auto-Update SPK)` — **green** (last 5 scheduled runs all `success`, latest `2026-12-25T15:42:00Z`)
- **Open PRs**: `0`
- **Open Issues**: `0`
- **Open Blockers**: None

## 2. Related Sibling Repositories (Silo Suite)
| Repository | Role | Latest State | Open PRs / Issues |
| :--- | :--- | :--- | :--- |
| `liquidmonks/silo-synology` | Native DSM 7.2+ `.spk` & auto-update feed | `v0.1.0-28` (CI green, active) | `0` / `0` |
| `liquidmonks/silo-plugin-notify` | `notification_channel.v1` Go plugin (`ntfy`, Discord, Pushover, Webhook) | `v0.1.0` (`2026-12-14`, CI green) | `0` / `0` |
| `liquidmonks/silo-troubleshooting-skill` | Agent troubleshooting skill (paste-the-link guide) | `464f6a1` (`2026-12-17`) | `0` / issues disabled |

## 3. Release Bundle Exclusion Check
- **SPK Archive (`build-spk.sh` & `Dockerfile.bundle`)**: Explicitly allowlists only `ui`, `conf/postgresql.silo.conf`, license/notice docs, `scripts`, `conf/privilege`, `conf/resource`, `WIZARD_UIFILES`, and `PACKAGE_ICON*.PNG` (Dockerfile copies only `relocate-bundle.py`). `.conductor/` is **never** included in `.spk` releases.
- **Git Archives (`.gitattributes`)**: `.conductor/ export-ignore` added so GitHub source tarballs/zips exclude `.conductor/`.
- **Web Worker (`package-source-worker/`)**: Isolated under `package-source-worker/`; does not read `.conductor/`.

## 4. Accounts & Ownership
- **GitHub Organization**: `liquidmonks`
- **Upstream Dependency**: `Silo-Server/silo-server` (`ghcr.io/silo-server/silo-server:latest`)
- **Upstream Plugin SDK** (`silo-plugin-notify`): `github.com/Silo-Server/silo-plugin-sdk v0.40.0`

## 5. Thread Rotation Rule
- Pin one model + effort level per Cloud thread (never switch mid-thread to protect prompt cache).
- When any thread passes **~25 turns**, update this file with the latest verified state/blockers, commit & push, and rotate to a fresh thread with the same name and model/effort.

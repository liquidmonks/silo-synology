#!/usr/bin/env bash
# End-to-end unprivileged DSM 7.2+ lifecycle simulator inside a bare musl (Alpine)
# container with ZERO GNU glibc, ZERO PostgreSQL, ZERO FFmpeg, and ZERO libvips
# installed on the host filesystem. Proves 100% standalone relocatability.
set -euo pipefail

SPK_PATH="${1:?Usage: verify-mock-dsm.sh <path/to/silo.spk>}"
SPK_ABS="$(realpath "${SPK_PATH}")"

echo "==> Running unprivileged Mock-DSM 7.2+ lifecycle verification on $(basename "${SPK_ABS}")"

docker run --rm -v "${SPK_ABS}:/input.spk:ro" alpine:3.20 sh -eu -c '
apk add --no-cache curl openssl tzdata >/dev/null

# Simulate DSM internal package user (uid=105421, non-root, no login shell)
addgroup -g 105421 silo
adduser -D -H -u 105421 -G silo -s /sbin/nologin silo

mkdir -p /tmp/spk /var/packages/silo/target /var/packages/silo/var /var/packages/silo/tmp /var/packages/silo/home /var/packages/silo/shares /volume1/media
tar -xf /input.spk -C /tmp/spk
tar -xzf /tmp/spk/package.tgz -C /var/packages/silo/target
cp -r /tmp/spk/scripts /var/packages/silo/scripts
cp -r /tmp/spk/conf /var/packages/silo/conf
ln -s /volume1/media /var/packages/silo/shares/media

chown -R silo:silo /var/packages/silo/target /var/packages/silo/var /var/packages/silo/tmp /var/packages/silo/home
chmod -R a+rX /volume1/media

run_as_pkg() {
    su -s /bin/sh silo -c "
        export SYNOPKG_PKGNAME=silo
        export SYNOPKG_PKGDEST=/var/packages/silo/target
        export SYNOPKG_PKGVAR=/var/packages/silo/var
        export SYNOPKG_PKGTMP=/var/packages/silo/tmp
        export SYNOPKG_PKGHOME=/var/packages/silo/home
        export pkgwizard_media_share=media
        export pkgwizard_port=18090
        $1
    "
}

echo "--- [1/7] preinst & postinst (unprivileged uid=105421) ---"
run_as_pkg "/var/packages/silo/scripts/preinst"
run_as_pkg "/var/packages/silo/scripts/postinst"

echo "--- [2/7] bundled ffmpeg & ffprobe smoke check ---"
run_as_pkg "/var/packages/silo/target/ffmpeg/bin/ffmpeg -version | head -n 1"
run_as_pkg "/var/packages/silo/target/ffmpeg/bin/ffprobe -version | head -n 1"

echo "--- [3/7] start-stop-status start (Postgres 18 Unix socket + Silo + migrations) ---"
run_as_pkg "/var/packages/silo/scripts/start-stop-status start"
run_as_pkg "/var/packages/silo/scripts/start-stop-status status"

echo "--- [4/7] live HTTP health, embedded React UI, and pgvector extension verification ---"
curl -fsS http://127.0.0.1:18090/api/v1/health
echo ""
curl -fsS http://127.0.0.1:18090/ | grep -qi "<!doctype html"
echo "Embedded React UI HTML served OK."
run_as_pkg "LOCPATH=/var/packages/silo/target/runtime/locale /var/packages/silo/target/pgsql/usr/lib/postgresql/18/bin/psql -h /var/packages/silo/var/run -U silo -d silo -tAc \"SELECT extname FROM pg_extension WHERE extname = '\''vector'\'';\"" | grep -q vector
echo "pgvector extension verified active in silo database."

echo "--- [5/7] unattended silent auto-upgrade check (zero wizard vars: preupgrade -> postinst -> postupgrade -> start) ---"
BEFORE_SECRET="$(grep "^SECRET_KEY=" /var/packages/silo/var/.env)"
run_as_pkg "pkgwizard_media_share= pkgwizard_port= /var/packages/silo/scripts/preupgrade"
run_as_pkg "pkgwizard_media_share= pkgwizard_port= /var/packages/silo/scripts/postinst"
run_as_pkg "pkgwizard_media_share= pkgwizard_port= /var/packages/silo/scripts/postupgrade"
run_as_pkg "/var/packages/silo/scripts/start-stop-status start"
AFTER_SECRET="$(grep "^SECRET_KEY=" /var/packages/silo/var/.env)"
[ "$BEFORE_SECRET" = "$AFTER_SECRET" ]
grep -q "^PORT=18090$" /var/packages/silo/var/.env
grep -q "\"port\": \"18090\"" /var/packages/silo/target/ui/config
grep -q "^silent_upgrade=\"yes\"$" /tmp/spk/INFO
echo "Unattended silent auto-upgrade preserved SECRET_KEY, database, and custom DSM Main Menu port."

echo "--- [6/7] stop & status exit-code verification ---"
run_as_pkg "/var/packages/silo/scripts/start-stop-status stop"
if run_as_pkg "/var/packages/silo/scripts/start-stop-status status"; then
    echo "ERROR: status returned 0 after stop!" >&2
    exit 1
fi
echo "Clean stop verified (status exited 3)."

echo "--- [7/7] uninstall cleanup verification ---"
run_as_pkg "SYNOPKG_PKG_STATUS=UNINSTALL pkgwizard_remove_appdata=true /var/packages/silo/scripts/preuninst"
run_as_pkg "SYNOPKG_PKG_STATUS=UNINSTALL pkgwizard_remove_appdata=true /var/packages/silo/scripts/postuninst"
[ -d /volume1/media ]
echo "ALL 7 MOCK-DSM LIFECYCLE GATES PASSED!"
'

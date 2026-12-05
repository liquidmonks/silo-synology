#!/usr/bin/env bash
# Build a 100% standalone, container-free Synology DSM 7.2+ native .spk package.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

: "${SILO_SPK_VERSION:=0.1.0-1}"
: "${SILO_SPK_ARCH:=x86_64}"
: "${SILO_BUILD_SOURCE:=official}"
: "${SILO_UPSTREAM_IMAGE:=ghcr.io/silo-server/silo-server:latest}"
: "${SILO_SOURCE_REF:=main}"
: "${OUT_DIR:=${HERE}/dist}"
: "${SOURCE_DATE_EPOCH:=1764720000}"

case "${SILO_BUILD_SOURCE}" in
    official) DOCKER_TARGET="export" ;;
    source)   DOCKER_TARGET="export_source" ;;
    *)
        echo "Unsupported SILO_BUILD_SOURCE='${SILO_BUILD_SOURCE}' (expected official or source)" >&2
        exit 1
        ;;
esac

case "${SILO_SPK_ARCH}" in
    x86_64|amd64)
        DOCKER_PLATFORM="linux/amd64"
        SILO_SPK_ARCH="x86_64"
        ;;
    armv8|aarch64|arm64)
        DOCKER_PLATFORM="linux/arm64"
        SILO_SPK_ARCH="armv8"
        ;;
    *)
        echo "Unsupported SILO_SPK_ARCH='${SILO_SPK_ARCH}' (expected x86_64 or armv8)" >&2
        exit 1
        ;;
esac

BUILD_REVISION="$(git -C "${HERE}" rev-parse --short=12 HEAD 2>/dev/null || echo "synology")"
BUILD_DATE="$(date -u -d "@${SOURCE_DATE_EPOCH}" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -r "${SOURCE_DATE_EPOCH}" +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || echo "2026-12-03T00:00:00Z")"

WORK="$(mktemp -d)"
PKGROOT="${WORK}/pkgroot"
STAGE="${WORK}/spkstage"
trap 'rm -rf "${WORK}"' EXIT

mkdir -p "${PKGROOT}" "${STAGE}" "${OUT_DIR}"

if [ -n "${PREBUILT_BUNDLE_DIR:-}" ]; then
    echo "==> Using prebuilt bundle directory ${PREBUILT_BUNDLE_DIR}"
    cp -a "${PREBUILT_BUNDLE_DIR}/." "${PKGROOT}/"
else
    echo "==> Building relocatable native bundle via Docker (${DOCKER_PLATFORM}, mode=${SILO_BUILD_SOURCE})"
    DOCKER_BUILDKIT=1 docker build \
        --pull \
        --platform "${DOCKER_PLATFORM}" \
        --file "${HERE}/Dockerfile.bundle" \
        --target "${DOCKER_TARGET}" \
        --build-arg "SILO_UPSTREAM_IMAGE=${SILO_UPSTREAM_IMAGE}" \
        --build-arg "SILO_SOURCE_REF=${SILO_SOURCE_REF}" \
        --build-arg "BUILD_REVISION=${BUILD_REVISION}" \
        --build-arg "BUILD_DATE=${BUILD_DATE}" \
        --output "type=local,dest=${PKGROOT}" \
        "${HERE}"
fi

echo "==> Staging DSM UI, PostgreSQL config, and AGPL-3.0 / attribution notices at root of package.tgz"
cp -r "${HERE}/ui" "${PKGROOT}/ui"
mkdir -p "${PKGROOT}/conf"
cp "${HERE}/conf/postgresql.silo.conf" "${PKGROOT}/conf/postgresql.silo.conf"
for notice in LICENSE THIRD_PARTY_NOTICES.md PLATFORM-EXCEPTION.md PACKAGING_NOTICE.md; do
    if [ -f "${HERE}/${notice}" ]; then
        cp "${HERE}/${notice}" "${PKGROOT}/${notice}"
    fi
done

tar_det() {
    local out="$1"
    shift
    tar --sort=name --owner=0 --group=0 --numeric-owner \
        --mtime="@${SOURCE_DATE_EPOCH}" -cf "${out}" "$@"
}

echo "==> Packing package.tgz (root entries extract directly to /var/packages/silo/target)"
tar_det "${WORK}/package.tar" -C "${PKGROOT}" .
gzip -n -4 < "${WORK}/package.tar" > "${STAGE}/package.tgz"
rm -f "${WORK}/package.tar"

PACKAGE_MD5="$(md5sum "${STAGE}/package.tgz" | awk '{print $1}')"
export SILO_SPK_VERSION SILO_SPK_ARCH SILO_PACKAGE_CHECKSUM="${PACKAGE_MD5}"

echo "==> Emitting DSM 7.2+ INFO (checksum=${PACKAGE_MD5})"
sh "${HERE}/INFO.sh" > "${STAGE}/INFO"

cp -r "${HERE}/scripts" "${STAGE}/scripts"
mkdir -p "${STAGE}/conf"
cp "${HERE}/conf/privilege" "${STAGE}/conf/privilege"
cp "${HERE}/conf/resource" "${STAGE}/conf/resource"
cp -r "${HERE}/WIZARD_UIFILES" "${STAGE}/WIZARD_UIFILES"
cp "${HERE}/PACKAGE_ICON.PNG" "${STAGE}/PACKAGE_ICON.PNG"
cp "${HERE}/PACKAGE_ICON_256.PNG" "${STAGE}/PACKAGE_ICON_256.PNG"
chmod 0755 "${STAGE}/scripts"/*

echo "==> Running DSM 7.2+ compliance pre-flight gates"
if grep -q '"run-as"[[:space:]]*:[[:space:]]*"root"' "${STAGE}/conf/privilege"; then
    echo "FATAL: conf/privilege requests root!" >&2
    exit 1
fi
if grep -q 'ContainerManager' "${STAGE}/INFO"; then
    echo "FATAL: INFO still references ContainerManager!" >&2
    exit 1
fi
python3 -m json.tool "${STAGE}/conf/privilege" >/dev/null
python3 -m json.tool "${STAGE}/conf/resource" >/dev/null
python3 -m json.tool "${PKGROOT}/ui/config" >/dev/null
python3 -m json.tool "${STAGE}/WIZARD_UIFILES/install_uifile" >/dev/null
python3 -m json.tool "${STAGE}/WIZARD_UIFILES/uninstall_uifile" >/dev/null
for s in "${STAGE}/scripts"/*; do
    sh -n "$s"
done

SPK="${OUT_DIR}/silo-${SILO_SPK_VERSION}-${SILO_SPK_ARCH}.spk"
# Note: AGPL-3.0 LICENSE, PLATFORM-EXCEPTION.md, THIRD_PARTY_NOTICES.md, and
# PACKAGING_NOTICE.md are installed inside package.tgz (/var/packages/silo/target/).
# Omitting a top-level LICENSE member from the outer .spk archive prevents DSM
# Package Center from blocking unattended background Auto-Updates (qupgrade=true).
MEMBERS=(INFO package.tgz scripts conf WIZARD_UIFILES PACKAGE_ICON.PNG PACKAGE_ICON_256.PNG)
tar_det "${SPK}" -C "${STAGE}" "${MEMBERS[@]}"

SPK_SHA256="$(sha256sum "${SPK}" | awk '{print $1}')"
SPK_SIZE="$(du -h "${SPK}" | awk '{print $1}')"
printf '%s  %s\n' "${SPK_SHA256}" "$(basename "${SPK}")" > "${SPK}.sha256"

echo "==> Successfully built native Synology DSM package:"
echo "    File   : ${SPK} (${SPK_SIZE})"
echo "    MD5    : ${PACKAGE_MD5} (package.tgz)"
echo "    SHA256 : ${SPK_SHA256}"

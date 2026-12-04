#!/bin/sh
# Emit Synology DSM 7.2+ INFO metadata to stdout.
set -eu

: "${SILO_SPK_VERSION:=0.1.0-1}"
: "${SILO_SPK_ARCH:=x86_64}"
: "${SILO_PACKAGE_CHECKSUM:=}"

case "$SILO_SPK_ARCH" in
  x86_64|amd64)
    DSM_ARCH_LIST="x86_64 apollolake avoton braswell broadwell broadwellnk broadwellnkv2 broadwellntbap denverton dockerx64 epyc7002 epyc7003 epyc7003ntb geminilake geminilakenk grantley purley kvmx64 v1000 v1000nk r1000 r1000nk"
    ;;
  armv8|aarch64|arm64)
    DSM_ARCH_LIST="armv8 aarch64 rtd1296 rtd1619b armada37xx"
    ;;
  *)
    DSM_ARCH_LIST="$SILO_SPK_ARCH"
    ;;
esac

: "${SILO_CHANGELOG:=Standalone native Synology DSM 7.2+ package with bundled private Unix-socket PostgreSQL 18 + pgvector, libvips, FFmpeg, and unattended Package Center auto-update support.}"

cat <<INFO
package="silo"
version="${SILO_SPK_VERSION}"
os_min_ver="7.2-64570"
displayname="Silo"
description="Standalone native Synology DSM media server for movies, series, audiobooks, ebooks, podcasts, and manga. Installs and auto-updates directly from Synology Package Center without Docker or Container Manager, bundling official Silo Server, private Unix-socket PostgreSQL 18 + pgvector, libvips, and FFmpeg. Native Synology DSM package built and maintained by Liquid Monks."
changelog="${SILO_CHANGELOG}"
maintainer="Liquid Monks"
maintainer_url="https://liquidmonks.com"
distributor="Liquid Monks"
distributor_url="https://github.com/liquidmonks/silo-synology"
helpurl="https://siloserver.org"
support_url="https://github.com/liquidmonks/silo-synology/issues"
arch="${DSM_ARCH_LIST}"
dsmuidir="ui"
dsmappname="com.liquidmonks.silo"
adminport="8090"
adminprotocol="http"
adminurl="/"
startable="yes"
ctl_stop="yes"
checkport="no"
support_conf_folder="yes"
silent_install="no"
silent_upgrade="yes"
silent_uninstall="no"
thirdparty="yes"
INFO

if [ -n "$SILO_PACKAGE_CHECKSUM" ]; then
  printf 'checksum="%s"\n' "$SILO_PACKAGE_CHECKSUM"
fi

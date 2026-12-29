#!/usr/bin/env bash
# SPDX-License-Identifier: MIT OR GPL-3.0-only
# Build an unsigned RPM using Fedora's official rpm-build; never install anything.
set -euo pipefail
root="$(cd -- "$(dirname -- "$0")" && pwd)"
dest="$(realpath -- "${1:-$root}")"
command -v rpmbuild >/dev/null || { echo 'Install the Fedora builder: sudo dnf install rpm-build' >&2; exit 1; }
command -v rpm >/dev/null || { echo 'Install Fedora rpm tools first.' >&2; exit 1; }
work="$(mktemp -d)"
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
rpmbuild --define "_topdir $work" --define "_sourcedir $root/src" -bb "$root/src/courseflow.spec"
pkg="$work/RPMS/noarch/courseflow-2.1.3-2.noarch.rpm"
test -s "$pkg"
rpm -K --nosignature "$pkg"
test "$(rpm -qp --qf '%{NAME}-%{VERSION}-%{RELEASE}.%{ARCH}' "$pkg")" = 'courseflow-2.1.3-2.noarch'
mkdir -p -- "$dest"
cp -- "$pkg" "$dest/"
printf '\nBuilt and verified: %s/courseflow-2.1.3-2.noarch.rpm\n' "$dest"

#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
if [[ -n "$(git status --porcelain)" ]]; then
    echo "Commit or stash changes before building a release." >&2
    exit 1
fi

version="$(python3 -c 'from quickly._versio import __version__; print(__version__)')"
debian_version="$(dpkg-parsechangelog -SVersion)"
if [[ "${debian_version%-*}" != "$version" ]]; then
    echo "Debian changelog upstream version must match quickly/_versio.py." >&2
    exit 1
fi
output="dist/debian/$debian_version"
if [[ -e "$output" ]]; then
    echo "Release output already exists: $output" >&2
    exit 1
fi

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
directory="quickly-$version"
mkdir -p "$work/$directory"
git archive HEAD | tar -x -C "$work/$directory"
tar -C "$work" --exclude="$directory/debian" -czf \
    "$work/quickly_${version}.orig.tar.gz" "$directory"
(cd "$work/$directory" && dpkg-buildpackage -us -uc -sa)

mkdir "$work/control"
dpkg-deb --control "$work/quickly_${debian_version}_all.deb" "$work/control"
test -f "$work/control/postinst"
if grep -q '/usr/share/quickly' "$work/control/postinst"; then
    echo "Post-installation script must not byte-compile template data." >&2
    exit 1
fi

mkdir -p "$output"
find "$work" -maxdepth 1 -type f -exec cp -t "$output" {} +
echo "Debian artifacts are in $output/"

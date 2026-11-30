#!/bin/sh
# Adds a built .deb to the repo and rebuilds the index.
#   tools/add_package.sh path/to/package.deb
# Older versions are left in debs/ (the index lists only the newest of each package).
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
[ -f "$1" ] || { echo "usage: tools/add_package.sh <file.deb>" >&2; exit 2; }
ID=$(dpkg-deb -f "$1" Package); VER=$(dpkg-deb -f "$1" Version); ARCH=$(dpkg-deb -f "$1" Architecture)
cp "$1" "$ROOT/debs/${ID}_${VER}_${ARCH}.deb"
mkdir -p "$ROOT/depictions/$ID"
[ -f "$ROOT/depictions/$ID/meta.json" ] || echo "note: no depictions/$ID/meta.json yet (the package will have no page or screenshots)"
exec python3 "$ROOT/tools/build_repo.py" --check

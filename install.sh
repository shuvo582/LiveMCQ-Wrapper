#!/usr/bin/env bash
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
apps="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
target="$apps/livemcq-native.desktop"

mkdir -p "$apps"
sed "s#@DIR@#$here#g" "$here/livemcq-native.desktop.in" > "$target"
chmod 644 "$target"

if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$apps" >/dev/null 2>&1 || true
fi

echo "Installed $target"

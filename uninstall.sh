#!/usr/bin/env bash
set -euo pipefail
uuid=openclaw-desktop-pulse@progretech.com
extension_dir="${XDG_DATA_HOME:-$HOME/.local/share}/gnome-shell/extensions/$uuid"
unit="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/openclaw-desktop-pulse.service"
bridge_dir="${XDG_DATA_HOME:-$HOME/.local/share}/openclaw-desktop-pulse"
if [[ -L $extension_dir || -L ${unit%/*} || -L $unit || -L $bridge_dir ]]; then echo 'Refusing symlinked uninstall location.' >&2; exit 1; fi
gnome-extensions disable "$uuid" || true
if [[ -f $unit ]]; then systemctl --user disable --now openclaw-desktop-pulse.service; unlink "$unit"; fi
for file in "$extension_dir/"{extension.js,presence.js,stylesheet.css,metadata.json} "$bridge_dir/bridge.py"; do
    if [[ -e $file || -L $file ]]; then unlink "$file"; fi
done
rmdir "$extension_dir" "$bridge_dir" 2>/dev/null || true
systemctl --user daemon-reload
printf 'Pulse removed; local sessions, wallpapers, other extensions and settings retained.\n'

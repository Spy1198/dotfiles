#!/usr/bin/env bash
# system/apply.sh: everything in this repo that needs root. Read it, then run it yourself:
#
#   sudo ./system/apply.sh --dry-run     # print what would happen, change nothing
#   sudo ./system/apply.sh               # do it
#
# Nothing in here is run by Claude or by install.sh --configs. It is idempotent.
#
# What it does (MSI Bravo 15, xHCI controllers 0000:07:00.3 and 0000:07:00.4):
#   1. /etc/tmpfiles.d/xhci-power.conf        keep 07:00.4's power/control at "on"
#   2. /usr/local/bin/usb-reset               unbind/bind every xHCI controller (Ctrl+Alt+Shift+U)
#   3. /etc/sudoers.d/usb-reset               let your user run usb-reset without a password
#   4. /usr/local/bin/usb-xhci-watchdog       log watcher, resets automatically
#   5. /etc/systemd/system/usb-xhci-watchdog.service, enabled and started
#
# It does NOT touch GRUB: usbcore.autosuspend=-1 is already on your kernel command line
# (see system/msi-bravo15/NOTES.md for the optional extra parameters).
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/msi-bravo15"
DRY=0
[ "${1:-}" = "--dry-run" ] && DRY=1

if [ "$DRY" = 0 ] && [ "$EUID" -ne 0 ]; then
  echo "Run as root: sudo $0   (or '$0 --dry-run' to only print)" >&2
  exit 1
fi

# The login user the sudoers rule is for: whoever ran sudo.
TARGET_USER="${SUDO_USER:-${USER:-}}"
if [ -z "$TARGET_USER" ] || [ "$TARGET_USER" = root ]; then
  echo "Cannot tell which user the sudoers rule is for. Run via sudo from your own account." >&2
  exit 1
fi

say() { printf '\033[1;36m==>\033[0m %s\n' "$*"; }
run() { if [ "$DRY" = 1 ]; then echo "[dry-run] $*"; else "$@"; fi; }

say "Hardware: xHCI controller present?"
if [ ! -e /sys/bus/pci/devices/0000:07:00.4 ]; then
  echo "0000:07:00.4 not found. This is for the MSI Bravo 15 only; stopping." >&2
  exit 1
fi

say "1-2. tmpfiles rule and usb-reset"
run install -Dm644 "$SRC/etc/tmpfiles.d/xhci-power.conf" /etc/tmpfiles.d/xhci-power.conf
run install -Dm755 "$SRC/usr/local/bin/usb-reset"         /usr/local/bin/usb-reset
run systemd-tmpfiles --create /etc/tmpfiles.d/xhci-power.conf

say "3. sudoers rule for $TARGET_USER (validated with visudo before install)"
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
sed "s|__USER__|$TARGET_USER|g" "$SRC/etc/sudoers.d/usb-reset" > "$tmp"
if visudo -cf "$tmp" >/dev/null; then
  run install -Dm440 "$tmp" /etc/sudoers.d/usb-reset
else
  echo "sudoers rule failed validation, not installed" >&2
  exit 1
fi

say "4-5. usb-xhci-watchdog"
run install -Dm755 "$SRC/usr/local/bin/usb-xhci-watchdog"             /usr/local/bin/usb-xhci-watchdog
run install -Dm644 "$SRC/etc/systemd/system/usb-xhci-watchdog.service" /etc/systemd/system/usb-xhci-watchdog.service
run systemctl daemon-reload
run systemctl enable --now usb-xhci-watchdog.service

say "Done. Check with:  systemctl status usb-xhci-watchdog   and   journalctl -u usb-xhci-watchdog -f"

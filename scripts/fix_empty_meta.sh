#!/bin/bash
# Deletes /.aibridge-cube/meta/meta.json ONLY if it is EMPTY (0 bytes), as left by a full disk.
# With the empty file eWeLink CUBE crashes at every start; without it, CUBE creates a new one.
# The Zigbee network is in configuration.yaml, which is not touched. Make a full backup first.
# Usage: sudo bash fix_empty_meta.sh /dev/diskXs7
set -euo pipefail
DEV="${1:?Give the partition, e.g. /dev/disk5s7}"
PATH="/opt/homebrew/opt/e2fsprogs/sbin:/usr/local/opt/e2fsprogs/sbin:$PATH"
command -v debugfs >/dev/null || { echo "ERROR: e2fsprogs is missing (brew install e2fsprogs)."; exit 1; }
F=/.aibridge-cube/meta/meta.json
NAME=$(dumpe2fs -h "$DEV" 2>/dev/null | awk -F: '/Filesystem volume name/{gsub(/ /,"",$2);print $2}') || true
[ "$NAME" = "oem" ] || { echo "ERROR: $DEV is not the 'oem' partition (found: '$NAME'). Stopping."; exit 1; }
echo ">>> Right partition: $DEV (oem)"
e2fsck -fy "$DEV" || true
LINE=$(debugfs -R "ls -l /.aibridge-cube/meta" "$DEV" 2>/dev/null | awk '$NF=="meta.json"')
echo ">>> Before: $LINE"
[ -n "$LINE" ] || { echo "meta.json is not there: nothing to do."; exit 0; }
SIZE=$(echo "$LINE" | awk '{print $6}')
[ "$SIZE" = "0" ] || { echo "meta.json is NOT empty ($SIZE bytes): leaving it alone. Stopping."; exit 1; }
echo "rm $F" | debugfs -w -f - "$DEV"
e2fsck -fy "$DEV" | tail -1 || true
echo ">>> After:"
debugfs -R "ls -l /.aibridge-cube/meta" "$DEV" 2>/dev/null
echo ">>> DONE. Unplug the USB-C cable from the computer and power the iHost with its own adapter."

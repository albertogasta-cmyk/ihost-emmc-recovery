#!/bin/bash
# Frees space on the iHost data partition ("oem"), shown to the computer with uboot-ums.txt.
# Deletes ONLY the log archives /download/logs/<13 digits>.tar.gz. Make a full backup first.
# Usage: sudo bash free_space.sh /dev/diskXs7
set -euo pipefail
DEV="${1:?Give the partition, e.g. /dev/disk5s7}"
PATH="/opt/homebrew/opt/e2fsprogs/sbin:/usr/local/opt/e2fsprogs/sbin:$PATH"
command -v debugfs >/dev/null || { echo "ERROR: e2fsprogs is missing (brew install e2fsprogs)."; exit 1; }

# 1) Safety: it must be the partition labelled "oem"
NAME=$(dumpe2fs -h "$DEV" 2>/dev/null | awk -F: '/Filesystem volume name/{gsub(/ /,"",$2);print $2}') || true
[ "$NAME" = "oem" ] || { echo "ERROR: $DEV is not the 'oem' partition (found: '$NAME'). Stopping."; exit 1; }
echo ">>> Right partition: $DEV (oem)"

# 2) Check and repair the filesystem (replays the pending journal)
e2fsck -fy "$DEV" || true

# 3) List, then delete only the .tar.gz archives in /download/logs
echo ">>> /download/logs before:"
debugfs -R 'ls -l /download/logs' "$DEV" 2>/dev/null
FILES=$(debugfs -R 'ls /download/logs' "$DEV" 2>/dev/null | tr -s ' ' '\n' | grep -E '^[0-9]{13}\.tar\.gz$' || true)
N=$(echo "$FILES" | grep -c . || true)
echo ">>> Archives to delete: $N"
[ "$N" -gt 0 ] || { echo "No archives found, nothing to do."; exit 0; }
for f in $FILES; do echo "rm /download/logs/$f"; done | debugfs -w -f - "$DEV"

# 4) Final check
e2fsck -fy "$DEV" | tail -2 || true
echo ">>> /download/logs after:"
debugfs -R 'ls -l /download/logs' "$DEV" 2>/dev/null
dumpe2fs -h "$DEV" 2>/dev/null | grep -E 'Block count|Free blocks'
echo ">>> DONE."

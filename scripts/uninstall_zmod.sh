#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="/opt/zmod_arcade"
BACKUP_DIR="/opt/zmod_arcade.bak"

rm -rf "${TARGET_DIR}"
if [ -d "${BACKUP_DIR}" ]; then
  mv "${BACKUP_DIR}" "${TARGET_DIR}"
fi
echo "Uninstall complete."

#!/usr/bin/env bash
set -euo pipefail

APP_DIR="/opt/zmod_arcade"
CANDIDATES=(/media/* /mnt/* /run/media/*/* /tmp/usb /opt/config/mod_data/usb)

for base in "${CANDIDATES[@]}"; do
  [ -d "$base" ] || continue
  for pkg in "$base"/ad5x-zmod-arcade-*.tar.gz "$base"/ad5x_update/ad5x-zmod-arcade-*.tar.gz; do
    [ -f "$pkg" ] || continue
    echo "Applying update package: $pkg"
    PYTHONPATH="$APP_DIR" python3 -c "from app.installer import install_and_replace_update; print(install_and_replace_update('$pkg', '$APP_DIR'))"
    exit 0
  done
done

echo "No update package found on USB/SD."
exit 1

#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="/opt/zmod_arcade"
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "Installing AD5X Z-Mod Arcade from ${SRC_DIR} to ${TARGET_DIR}..."
mkdir -p "${TARGET_DIR}"
cp -r "${SRC_DIR}/app" "${TARGET_DIR}/"
cp -r "${SRC_DIR}/scripts" "${TARGET_DIR}/"
cp "${SRC_DIR}/VERSION" "${TARGET_DIR}/VERSION"
mkdir -p "${TARGET_DIR}/games"
chmod +x "${TARGET_DIR}/scripts/"*.sh

echo "Installed to ${TARGET_DIR}. Run: cd ${TARGET_DIR} && python3 -m app.main"

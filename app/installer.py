import json
import os
import shutil
import tarfile
from typing import Dict, List

from app.config import BACKUP_DIR, GAMES_DIR, USB_MOUNT_CANDIDATES, VERSION_FILE


def get_installed_version() -> str:
    if os.path.isfile(VERSION_FILE):
        with open(VERSION_FILE, "r", encoding="utf-8") as fh:
            ver = fh.read().strip()
            if ver:
                return ver
    return "unknown"


def _safe_listdir(path: str) -> List[str]:
    try:
        return os.listdir(path)
    except OSError:
        return []


def _has_payload(path: str) -> bool:
    return (
        os.path.isdir(os.path.join(path, "ad5x_games"))
        or os.path.isdir(os.path.join(path, "ad5x_update"))
        or any(
            name.startswith("ad5x-zmod-arcade-") and name.endswith(".tar.gz")
            for name in _safe_listdir(path)
        )
    )


def discover_usb_roots() -> List[str]:
    roots: List[str] = []
    for base in USB_MOUNT_CANDIDATES:
        if not os.path.isdir(base):
            continue
        if _has_payload(base):
            roots.append(base)
        for entry in sorted(_safe_listdir(base)):
            full = os.path.join(base, entry)
            if os.path.isdir(full) and _has_payload(full):
                roots.append(full)
    return list(dict.fromkeys(roots))


def find_available_games() -> List[Dict[str, str]]:
    games: List[Dict[str, str]] = []
    for root in discover_usb_roots():
        src_dir = os.path.join(root, "ad5x_games")
        if not os.path.isdir(src_dir):
            continue
        for item in sorted(_safe_listdir(src_dir)):
            full = os.path.join(src_dir, item)
            if item.endswith(".tar.gz") and os.path.isfile(full):
                game_id = item[:-7]
                games.append({"id": game_id, "name": game_id, "source": full, "type": "archive"})
            elif os.path.isdir(full):
                game_id = item
                name = item
                manifest_file = os.path.join(full, "manifest.json")
                if os.path.isfile(manifest_file):
                    try:
                        with open(manifest_file, "r", encoding="utf-8") as mf:
                            data = json.load(mf)
                            game_id = str(data.get("id", game_id))
                            name = str(data.get("name", name))
                    except Exception:
                        pass
                games.append({"id": game_id, "name": name, "source": full, "type": "dir"})
    return games


def list_installed_games() -> List[Dict[str, str]]:
    installed: List[Dict[str, str]] = []
    if not os.path.isdir(GAMES_DIR):
        return installed
    for item in sorted(_safe_listdir(GAMES_DIR)):
        full = os.path.join(GAMES_DIR, item)
        if not os.path.isdir(full):
            continue
        game_id = item
        name = item
        manifest_file = os.path.join(full, "manifest.json")
        if os.path.isfile(manifest_file):
            try:
                with open(manifest_file, "r", encoding="utf-8") as mf:
                    data = json.load(mf)
                    game_id = str(data.get("id", game_id))
                    name = str(data.get("name", name))
            except Exception:
                pass
        installed.append({"id": game_id, "name": name, "path": full})
    return installed


def _safe_extract_tar(archive_path: str, dest_dir: str) -> None:
    abs_dest = os.path.abspath(dest_dir)
    with tarfile.open(archive_path, "r:gz") as tf:
        for member in tf.getmembers():
            target = os.path.abspath(os.path.join(abs_dest, member.name))
            if not (target == abs_dest or target.startswith(abs_dest + os.sep)):
                raise ValueError(f"Unsafe path in archive: {member.name}")
        tf.extractall(path=abs_dest)


def install_game_from_source(source_path: str, game_id: str) -> Dict[str, object]:
    clean_id = "".join(ch for ch in game_id if ch.isalnum() or ch in ("-", "_")).strip()
    if not clean_id:
        return {"ok": False, "message": "Invalid game ID."}

    os.makedirs(GAMES_DIR, exist_ok=True)
    target_dir = os.path.join(GAMES_DIR, clean_id)
    if os.path.exists(target_dir):
        shutil.rmtree(target_dir)
    os.makedirs(target_dir, exist_ok=True)

    try:
        if os.path.isfile(source_path) and source_path.endswith(".tar.gz"):
            _safe_extract_tar(source_path, target_dir)
        elif os.path.isdir(source_path):
            shutil.copytree(source_path, target_dir, dirs_exist_ok=True)
        else:
            return {"ok": False, "message": f"Unsupported source: {source_path}"}
        return {"ok": True, "message": f"Installed game '{clean_id}'."}
    except Exception as exc:
        return {"ok": False, "message": f"Game install failed: {exc}"}


def find_update_packages() -> List[str]:
    found: List[str] = []
    for root in discover_usb_roots():
        for folder in [root, os.path.join(root, "ad5x_update")]:
            if not os.path.isdir(folder):
                continue
            for name in sorted(_safe_listdir(folder)):
                if name.startswith("ad5x-zmod-arcade-") and name.endswith(".tar.gz"):
                    found.append(os.path.join(folder, name))
    return list(dict.fromkeys(found))


def install_and_replace_update(archive_path: str, app_dir: str) -> Dict[str, object]:
    if not os.path.isfile(archive_path):
        return {"ok": False, "message": f"Update archive not found: {archive_path}"}

    staging_dir = f"{app_dir}.staging"
    games_backup_dir = f"{app_dir}.games_tmp"
    if os.path.exists(staging_dir):
        shutil.rmtree(staging_dir)
    os.makedirs(staging_dir, exist_ok=True)

    try:
        _safe_extract_tar(archive_path, staging_dir)

        entries = os.listdir(staging_dir)
        payload_dir = staging_dir
        if len(entries) == 1 and os.path.isdir(os.path.join(staging_dir, entries[0])):
            payload_dir = os.path.join(staging_dir, entries[0])

        if os.path.exists(games_backup_dir):
            shutil.rmtree(games_backup_dir)
        if os.path.isdir(GAMES_DIR):
            shutil.copytree(GAMES_DIR, games_backup_dir)

        if os.path.exists(BACKUP_DIR):
            shutil.rmtree(BACKUP_DIR)
        if os.path.exists(app_dir):
            shutil.move(app_dir, BACKUP_DIR)

        shutil.move(payload_dir, app_dir)

        os.makedirs(os.path.join(app_dir, "games"), exist_ok=True)
        if os.path.isdir(games_backup_dir):
            for entry in os.listdir(games_backup_dir):
                src_item = os.path.join(games_backup_dir, entry)
                dst_item = os.path.join(app_dir, "games", entry)
                if not os.path.exists(dst_item):
                    if os.path.isdir(src_item):
                        shutil.copytree(src_item, dst_item)
                    else:
                        shutil.copy2(src_item, dst_item)
            shutil.rmtree(games_backup_dir, ignore_errors=True)

        shutil.rmtree(staging_dir, ignore_errors=True)
        new_ver = get_installed_version()
        return {"ok": True, "message": f"Replaced with version {new_ver}. Restarting UI..."}

    except Exception as exc:
        if os.path.isdir(BACKUP_DIR) and not os.path.exists(app_dir):
            shutil.move(BACKUP_DIR, app_dir)
        shutil.rmtree(staging_dir, ignore_errors=True)
        shutil.rmtree(games_backup_dir, ignore_errors=True)
        return {"ok": False, "message": f"Update failed & rolled back: {exc}"}

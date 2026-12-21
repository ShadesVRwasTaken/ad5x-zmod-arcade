import os

APP_DIR = os.environ.get("ZMOD_ARCADE_DIR", "/opt/zmod_arcade")
BACKUP_DIR = os.environ.get("ZMOD_ARCADE_BACKUP", "/opt/zmod_arcade.bak")
GAMES_DIR = os.path.join(APP_DIR, "games")
VERSION_FILE = os.path.join(APP_DIR, "VERSION")

USB_MOUNT_CANDIDATES = [
    "/media",
    "/mnt",
    "/run/media",
    "/tmp/usb",
    "/opt/config/mod_data/usb",
]

UI_HOST = os.environ.get("ZMOD_ARCADE_HOST", "0.0.0.0")
UI_PORT = int(os.environ.get("ZMOD_ARCADE_PORT", "8088"))

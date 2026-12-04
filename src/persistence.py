
import json

from pathlib import Path


SETTINGS_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "settings.json"
)


def load_settings():
    if not SETTINGS_PATH.is_file():
        return {"fullscreen": False}

    with SETTINGS_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def save_settings(settings):
    with SETTINGS_PATH.open("w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4)
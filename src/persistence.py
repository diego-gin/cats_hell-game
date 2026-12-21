import json
from pathlib import Path

from settings import AudioSettings, DisplaySettings, BloodSettings

SETTINGS_PATH = Path(__file__).resolve().parent.parent / "data" / "settings.json"


def load_settings():
    settings = {
        "fullscreen": False,
        "resolution": list(DisplaySettings.RESOLUTIONS[0]),
        "master_volume": AudioSettings.MASTER_VOLUME,
        "music_volume": AudioSettings.MUSIC_VOLUME,
        "blood": BloodSettings.ENABLED,
    }

    if SETTINGS_PATH.is_file():
        with SETTINGS_PATH.open(encoding="utf-8") as file:
            settings.update(json.load(file))

    return settings


def save_settings(settings):
    SETTINGS_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with SETTINGS_PATH.open("w", encoding="utf-8") as file:
        json.dump(settings, file, indent=4)

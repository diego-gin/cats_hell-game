import json
import random

from settings import ROOT_DIR

import pygame


class AudioResources:
    def __init__(self):
        root = ROOT_DIR

        self.directory = root / "assets" / "audio"

        catalog_path = root / "data" / "audio.json"

        with catalog_path.open(encoding="utf-8") as file:
            self.catalog = json.load(file)

        self.sounds = {}
        self.sound_files = {}

    # Identify sound class
    def get_sound_name(self, category, effect_name, source=None):
        if category == "menu":
            return f"menu.effects.{effect_name}"

        if category == "player":
            return f"characters.cat.effects.{effect_name}"

        if category == "weapons":
            return f"gameplay.weapons.{source}.{effect_name}"

        if category == "items":
            return f"gameplay.items.{effect_name}"

        if category == "emitter":
            return f"{source}.effects.{effect_name}"

    def get_character_name(self, name):
        return f"characters.{name}"

    def get_resource_settings(self, name):
        settings = self.catalog

        for key in name.split("."):
            if key not in settings:
                return None

            settings = settings[key]

        return settings

    def get_music_playlist(self):
        playlist = []

        for track in self.catalog["music"]["gameplay"]:
            path = self.directory / track["path"]

            if not path.is_file():
                continue

            playlist.append(
                {
                    "path": path,
                    "volume": track.get("volume", 1.0),
                }
            )

        return playlist

    # Load in cache
    def load_sounds(self, name):
        if name in self.sounds:
            return

        settings = self.get_resource_settings(name)

        if settings is None:
            self.sounds[name] = []
            return

        sounds = []

        for relative_path in settings["paths"]:
            if relative_path not in self.sound_files:
                path = self.directory / relative_path

                if not path.is_file():
                    continue

                self.sound_files[relative_path] = pygame.mixer.Sound(str(path))

            sound = self.sound_files[relative_path]
            sounds.append(sound)

        self.sounds[name] = sounds

    def preload_effects(self, name):
        settings = self.get_resource_settings(name)

        if settings is None:
            return

        for effect_name in settings:
            self.load_sounds(f"{name}.{effect_name}")

    # Getting resources
    def get_sounds(self, name):
        self.load_sounds(name)

        return self.sounds[name]

    def get_sound(self, name):
        sounds = self.get_sounds(name)

        if not sounds:
            return None

        return random.choice(sounds)

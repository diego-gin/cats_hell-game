
import json
from pathlib import Path


def load_weapon_settings():
    directory = Path(__file__).resolve().parents[2]
    path = directory / "data" / "weapons.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


class Weapons:
    def __init__(self):
        self.settings = load_weapon_settings()

        self.equipped_weapon = "claws"
        self.carried_weapon = None

        self.ammo = 0
        self.reserve_ammo = 0

        self.attacking = False
        self.attack_timer = 0.0

        self.reloading = False
        self.reload_timer = 0.0


    def get_equipped_settings(self):
        return self.settings[self.equipped_weapon]
import json
import math

from settings import ROOT_DIR, ItemSettings, AnimationSettings

from .animation import Animation


def load_item_settings():
    directory = ROOT_DIR
    path = directory / "data" / "items.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


class Item:
    def __init__(self, name, position, settings):
        self.name = name
        self.position = position
        self.settings = settings

        self.type = settings["type"]
        self.amount = settings.get("amount", 0)

        scale_multiplier = settings.get("scale_multiplier", 1.0)
        self.scale = ItemSettings.SCALE * scale_multiplier

        self.resources = None
        self.animation = None

        self.collected = False

    def set_resources(self, resources):
        self.resources = resources

        animation_settings = {
            "fps": self.settings.get("fps") or AnimationSettings.FPS,
            "loop": True,
        }

        self.animation = Animation(
            resources["data"],
            animation_settings,
        )

    def update(self, dt):
        if self.collected:
            return

        if self.animation is not None:
            self.animation.update(dt)

    def check_contact(self, player):
        if self.collected or player.dead:
            return False

        item_x, item_y, item_z = self.position
        player_x, player_y, player_z = player.get_position()

        distance_x = item_x - player_x
        distance_z = item_z - player_z

        distance = math.hypot(distance_x, distance_z)

        if distance > ItemSettings.PICKUP_RADIUS + player.radius:
            return False

        player_top = player_y + player.height
        item_top = item_y + self.scale

        return player_y <= item_top and player_top >= item_y

    def collect(self, player):
        if not self.check_contact(player):
            return False

        collected = False

        if self.type == "health":
            collected = player.heal(self.amount)

        elif self.type == "armor":
            collected = player.restore_armor(self.amount)

        elif self.type == "weapon":
            player.weapons.collect_weapon(self.name)
            collected = True

        self.collected = collected

        return collected

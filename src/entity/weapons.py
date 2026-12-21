import json

from settings import ROOT_DIR
from .combat import calculate_attack_interval


def load_weapon_settings():
    directory = ROOT_DIR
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
        self.shot_cooldown = 0.0
        self.previous_attack_pressed = False
        self.reloading = False
        self.reload_timer = 0.0

        self.sound_events = []
        self.cancelled_sound_events = []

    def get_equipped_settings(self):
        return self.settings[self.equipped_weapon]

    def get_attack_progress(self):
        if not self.attacking:
            return 0.0

        settings = self.get_equipped_settings()

        attack_rate = settings["attack_rate"]
        duration = settings["animation_duration"] / attack_rate

        progress = self.attack_timer / duration

        return min(1.0, progress)

    def set_reload_duration(self, weapon_name, duration):
        if duration is None or duration <= 0:
            return

        self.settings[weapon_name]["reload_time"] = duration

    def refill_ammo(self):
        settings = self.settings[self.carried_weapon]

        if settings["attack_type"] == "melee":
            self.ammo = 0
            self.reserve_ammo = 0
            return

        self.ammo = settings["magazine_capacity"]
        self.reserve_ammo = settings["total_ammo"] - self.ammo

    def start_reload(self):
        settings = self.get_equipped_settings()

        if settings["attack_type"] != "ranged":
            return

        if self.reloading or self.reserve_ammo <= 0:
            return

        if self.ammo >= settings["magazine_capacity"]:
            return

        self.reloading = True
        self.reload_timer = settings["reload_time"]
        self.sound_events.append((self.equipped_weapon, "reload"))

    def finish_reload(self):
        settings = self.get_equipped_settings()

        missing_ammo = settings["magazine_capacity"] - self.ammo
        transferred_ammo = min(missing_ammo, self.reserve_ammo)

        self.ammo += transferred_ammo
        self.reserve_ammo -= transferred_ammo

        self.reloading = False
        self.reload_timer = 0.0

    def update_reload(self, dt):
        self.reload_timer -= dt

        if self.reload_timer <= 0.0:
            self.finish_reload()

    def cancel_actions(self):
        if self.attacking:
            event = (self.equipped_weapon, "attack")
            self.cancelled_sound_events.append(event)

        if self.reloading:
            event = (self.equipped_weapon, "reload")
            self.cancelled_sound_events.append(event)

        for event in self.cancelled_sound_events:
            if event in self.sound_events:
                self.sound_events.remove(event)

        self.attacking = False
        self.attack_timer = 0.0

        self.reloading = False
        self.reload_timer = 0.0

    def switch_weapon(self):
        if self.carried_weapon is None:
            return

        self.cancel_actions()

        if self.equipped_weapon == "claws":
            self.equipped_weapon = self.carried_weapon
        else:
            self.equipped_weapon = "claws"

        self.sound_events.append((self.equipped_weapon, "switch"))

    def discard_weapon(self):
        self.cancel_actions()

        self.carried_weapon = None
        self.equipped_weapon = "claws"

        self.ammo = 0
        self.reserve_ammo = 0

    def collect_weapon(self, name):
        self.sound_events.append((name, "pickup"))

        if name == self.carried_weapon:
            self.cancel_actions()
            self.refill_ammo()
            return

        self.discard_weapon()

        self.carried_weapon = name
        self.equipped_weapon = name

        self.refill_ammo()

    def start_attack(self):
        self.attacking = True
        self.attack_timer = 0.0
        self.sound_events.append((self.equipped_weapon, "attack"))

    def update_melee_attack(self, dt, attack_pressed):
        settings = self.get_equipped_settings()

        attack_rate = settings["attack_rate"]
        duration = settings["animation_duration"] / attack_rate
        impact_time = settings["impact_time"] / attack_rate

        if not self.attacking:
            if not attack_pressed:
                return False

            self.start_attack()

        previous_time = self.attack_timer

        self.attack_timer += dt

        impact = previous_time < impact_time <= self.attack_timer

        if self.attack_timer >= duration:
            self.attacking = False
            self.attack_timer = 0.0

        return impact

    def update_ranged_attack(self, attack_pressed, attack_requested):
        settings = self.get_equipped_settings()

        if self.ammo <= 0:
            return False

        if self.shot_cooldown > 0.0:
            return False

        if settings["automatic"]:
            can_fire = attack_pressed
        else:
            can_fire = attack_requested

        if not can_fire:
            return False

        self.shot_cooldown = calculate_attack_interval(settings["attack_rate"])

        self.ammo -= 1

        self.sound_events.append((self.equipped_weapon, "attack"))

        return True

    def update(self, dt, attack_pressed):
        self.shot_cooldown = max(0.0, self.shot_cooldown - dt)

        attack_requested = attack_pressed and not self.previous_attack_pressed

        self.previous_attack_pressed = attack_pressed

        if self.reloading:
            self.update_reload(dt)
            return False

        settings = self.get_equipped_settings()

        if settings["attack_type"] == "melee":
            return self.update_melee_attack(dt, attack_pressed)

        if settings["attack_type"] == "ranged":
            if self.ammo == 0:
                if self.reserve_ammo > 0:
                    self.start_reload()
                else:
                    self.discard_weapon()

                return False

            return self.update_ranged_attack(
                attack_pressed,
                attack_requested,
            )

        return False

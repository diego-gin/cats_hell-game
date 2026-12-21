import json
import pygame

from settings import ROOT_DIR, DisplaySettings, HUDSettings, PlayerSettings
from ui.bar import render_bar
from .boss_health import BossHealthBar


def scale_pair(pair, resolution):
    reference_width, reference_height = HUDSettings.REFERENCE_SIZE
    width, height = resolution

    scale_x = width / reference_width
    scale_y = height / reference_height

    x, y = pair

    return (round(x * scale_x), round(y * scale_y))


class HUD:
    def __init__(self):
        self.root = ROOT_DIR

        self.resolution = DisplaySettings.HUD_RESOLUTION

        self.font = self.load_font()

        self.images = {}
        self.load_images()

        self.boss_health = BossHealthBar(self.scale)

        self.reset()

    def scale(self, pair):
        return scale_pair(pair, self.resolution)

    def load_font(self):
        path = HUDSettings.FONT_PATH

        if path is not None:
            path = str(self.root / path)

        _, font_size = self.scale((0, HUDSettings.FONT_SIZE))

        return pygame.font.Font(path, max(1, font_size))

    def load_image(self, path, size):
        if path is None:
            return None

        path = self.root / path

        if not path.is_file():
            return None

        image = pygame.image.load(str(path))
        image = pygame.transform.scale(image, self.scale(size))

        image.fill((*HUDSettings.COLOR, 255), special_flags=pygame.BLEND_RGBA_MULT)

        return image

    def load_images(self):
        path = self.root / "data" / "hud.json"

        with path.open(encoding="utf-8") as file:
            resources = json.load(file)

        for name in ("health", "armor"):
            self.images[name] = self.load_image(resources[name], HUDSettings.ICON_SIZE)

        self.images["sprint"] = self.load_image(
            resources["sprint"], HUDSettings.SPRINT_ICON_SIZE
        )

        for name, path in resources["weapons"].items():
            self.images[name] = self.load_image(path, HUDSettings.WEAPON_ICON_SIZE)

    def reset(self):
        self.stamina_hide_timer = 0.0
        self.stamina_opacity = 0

        self.boss_health.reset()

    def update(self, dt, player):
        self.update_stamina(dt, player.stamina)

        self.boss_health.update(dt)

    def update_stamina(self, dt, stamina):
        if stamina < PlayerSettings.MAX_STAMINA:
            self.stamina_hide_timer = 0.0
            self.stamina_opacity = 255
            return

        if self.stamina_opacity == 0:
            return

        self.stamina_hide_timer += dt

        delay = HUDSettings.STAMINA_HIDE_DELAY
        duration = HUDSettings.STAMINA_FADE_DURATION

        fade_time = max(0.0, self.stamina_hide_timer - delay)
        progress = min(1.0, fade_time / duration)

        self.stamina_opacity = int(255 * (1.0 - progress))

    def render_image(self, canvas, name, position):
        image = self.images.get(name)

        if image is not None:
            canvas.blit(image, position)

    def render_text(self, canvas, text, position):
        surface = self.font.render(str(text), False, HUDSettings.COLOR)

        canvas.blit(surface, position)

        return surface.get_width()

    def render_indicator(self, canvas, name, value, position):
        x, y = self.scale(position)

        icon_width, icon_height = self.scale(HUDSettings.ICON_SIZE)

        spacing, _ = self.scale((HUDSettings.ICON_SPACING, 0))

        self.render_image(canvas, name, (x, y))

        text_x = x + icon_width + spacing
        text_y = y + (icon_height - self.font.get_height()) // 2

        self.render_text(canvas, int(value), (text_x, text_y))

    def render_weapon(self, canvas, weapons):
        settings = weapons.get_equipped_settings()
        weapon_name = weapons.equipped_weapon

        right, y = self.scale(HUDSettings.WEAPON_POSITION)

        icon_width, icon_height = self.scale(HUDSettings.WEAPON_ICON_SIZE)

        if settings["attack_type"] == "melee":
            x = right - icon_width

            self.render_image(canvas, weapon_name, (x, y))
            return

        spacing, _ = self.scale((HUDSettings.AMMO_SPACING, 0))

        text = f"{weapons.ammo} | {weapons.reserve_ammo}"
        text_width, text_height = self.font.size(text)

        text_x = right - text_width
        text_y = y + (icon_height - text_height) // 2

        icon_x = text_x - spacing - icon_width

        self.render_image(canvas, weapon_name, (icon_x, y))
        self.render_text(canvas, text, (text_x, text_y))

    def render_stamina(self, canvas, stamina):
        if self.stamina_opacity == 0:
            return

        progress = stamina / PlayerSettings.MAX_STAMINA
        progress = max(0.0, min(1.0, progress))

        bar_width, bar_height = self.scale(HUDSettings.STAMINA_SIZE)

        icon_width, icon_height = self.scale(HUDSettings.SPRINT_ICON_SIZE)

        spacing, _ = self.scale((HUDSettings.ICON_SPACING, 0))

        width = icon_width + spacing + bar_width
        height = max(icon_height, bar_height)

        surface = pygame.Surface((width, height), pygame.SRCALPHA)

        icon_y = (height - icon_height) // 2

        self.render_image(surface, "sprint", (0, icon_y))

        bar_x = icon_width + spacing
        bar_y = (height - bar_height) // 2

        bar_rect = pygame.Rect(
            bar_x,
            bar_y,
            bar_width,
            bar_height,
        )

        render_bar(surface, bar_rect, progress)

        surface.set_alpha(self.stamina_opacity)

        canvas.blit(surface, self.scale(HUDSettings.STAMINA_POSITION))

    def render(self, canvas, player):
        self.render_indicator(
            canvas, "health", player.health, HUDSettings.HEALTH_POSITION
        )

        self.render_indicator(canvas, "armor", player.armor, HUDSettings.ARMOR_POSITION)

        self.render_stamina(canvas, player.stamina)
        self.render_weapon(canvas, player.weapons)

        self.boss_health.render(canvas)

        canvas.set_alpha(HUDSettings.OPACITY)

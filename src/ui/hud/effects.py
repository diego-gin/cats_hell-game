import numpy as np
import pygame

from settings import DisplaySettings, HUDEffectsSettings


class HUDEffects:
    def __init__(self):
        self.vignette = self.create_vignette()
        self.reset()

    def create_vignette(self):
        settings = HUDEffectsSettings
        width, height = DisplaySettings.INTERNAL_RESOLUTION

        x = np.linspace(-1.0, 1.0, width)
        y = np.linspace(-1.0, 1.0, height)

        grid_x, grid_y = np.meshgrid(x, y, indexing="ij")

        distance = np.maximum(np.abs(grid_x), np.abs(grid_y))

        start = settings.VIGNETTE_START

        progress = (distance - start) / (1.0 - start)
        progress = np.clip(progress, 0.0, 1.0)

        gradient = progress**settings.VIGNETTE_FALLOFF

        alpha = gradient * settings.VIGNETTE_OPACITY
        alpha = alpha.astype(np.uint8)

        surface = pygame.Surface((width, height), pygame.SRCALPHA)

        surface.fill(settings.VIGNETTE_COLOR)

        pixels = pygame.surfarray.pixels_alpha(surface)
        pixels[:] = alpha
        del pixels

        return surface

    def reset(self):
        self.damage_timers = {
            "top": 0.0,
            "bottom": 0.0,
            "left": 0.0,
            "right": 0.0,
        }

        self.vignette_opacity = 0.0

    def update(self, dt, damage_directions, health):
        self.update_damage(dt, damage_directions)
        self.update_vignette(dt, health)

    def update_damage(self, dt, damage_directions):
        for direction, timer in self.damage_timers.items():
            self.damage_timers[direction] = max(0.0, timer - dt)

        for direction in damage_directions:
            self.damage_timers[direction] = HUDEffectsSettings.DAMAGE_DURATION

    def update_vignette(self, dt, health):
        settings = HUDEffectsSettings
        threshold = settings.LOW_HEALTH_THRESHOLD

        if health <= threshold:
            duration = settings.VIGNETTE_FADE_IN_DURATION

            self.vignette_opacity = min(1.0, self.vignette_opacity + dt / duration)

        elif health > threshold:
            duration = settings.VIGNETTE_FADE_OUT_DURATION

            self.vignette_opacity = max(0.0, self.vignette_opacity - dt / duration)

    def get_damage_triangles(self, center):
        x, y = center

        distance = HUDEffectsSettings.DAMAGE_DISTANCE
        width = HUDEffectsSettings.DAMAGE_TRIANGLE_WIDTH
        height = HUDEffectsSettings.DAMAGE_TRIANGLE_HEIGHT

        half_width = width / 2
        outer_distance = distance + height

        top = (
            (x, y - distance),
            (x - half_width, y - outer_distance),
            (x + half_width, y - outer_distance),
        )

        bottom = (
            (x, y + distance),
            (x - half_width, y + outer_distance),
            (x + half_width, y + outer_distance),
        )

        left = (
            (x - distance, y),
            (x - outer_distance, y - half_width),
            (x - outer_distance, y + half_width),
        )

        right = (
            (x + distance, y),
            (x + outer_distance, y - half_width),
            (x + outer_distance, y + half_width),
        )

        return {
            "top": top,
            "bottom": bottom,
            "left": left,
            "right": right,
        }

    def render_damage(self, canvas):
        if not any(self.damage_timers.values()):
            return

        settings = HUDEffectsSettings

        surface = pygame.Surface(
            canvas.get_size(),
            pygame.SRCALPHA,
        )

        center = canvas.get_rect().center
        triangles = self.get_damage_triangles(center)

        for direction, timer in self.damage_timers.items():
            if timer <= 0:
                continue

            progress = timer / settings.DAMAGE_DURATION
            opacity = int(settings.DAMAGE_OPACITY * progress)

            color = (*settings.DAMAGE_COLOR, opacity)

            pygame.draw.polygon(
                surface,
                color,
                triangles[direction],
            )

        canvas.blit(surface, (0, 0))

    def render_vignette(self, canvas):
        if self.vignette_opacity <= 0:
            return

        opacity = int(255 * self.vignette_opacity)

        self.vignette.set_alpha(opacity)

        canvas.blit(self.vignette, (0, 0))

    def render(self, canvas):
        self.render_vignette(canvas)
        self.render_damage(canvas)

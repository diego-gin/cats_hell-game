import random

import pygame

from settings import ROOT_DIR, MuzzleFlashSettings


class MuzzleFlash:
    def __init__(self):
        self.sprites = []

        self.load_sprites()
        self.reset()

    def load_sprites(self):
        root = ROOT_DIR
        directory = root / "assets" / "sprites" / "effects" / "muzzle_flash"

        for path in sorted(directory.glob("*.png")):
            sprite = pygame.image.load(str(path))
            self.sprites.append(sprite)

    def reset(self):
        self.sprite = None
        self.remaining_time = 0.0
        self.weapon_name = None

    def trigger(self, weapon_name):
        if not self.sprites:
            return

        sprite = random.choice(self.sprites)

        scale = random.uniform(*MuzzleFlashSettings.SCALE_RANGE)
        rotation = random.uniform(*MuzzleFlashSettings.ROTATION_RANGE)

        size = MuzzleFlashSettings.SIZE * scale
        factor = size / max(sprite.get_size())

        self.sprite = pygame.transform.rotozoom(
            sprite,
            rotation,
            factor,
        )

        self.weapon_name = weapon_name
        self.remaining_time = MuzzleFlashSettings.DURATION

    def update(self, dt):
        self.remaining_time = max(
            0.0,
            self.remaining_time - dt,
        )

    def get_intensity(self):
        return self.remaining_time / MuzzleFlashSettings.DURATION

    def render(self, canvas, position, scale=1.0):
        if self.sprite is None or self.remaining_time <= 0.0:
            return

        progress = self.get_intensity()

        opacity = MuzzleFlashSettings.OPACITY * progress

        width, height = self.sprite.get_size()

        size = (
            max(1, round(width * scale)),
            max(1, round(height * scale)),
        )

        sprite = pygame.transform.smoothscale(self.sprite, size)
        sprite.set_alpha(round(255 * opacity))

        rect = sprite.get_rect(center=(round(position[0]), round(position[1])))

        canvas.blit(sprite, rect)

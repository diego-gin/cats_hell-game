from pathlib import Path
import pygame

from settings import ROOT_DIR, BossHealthSettings


class BossHealthBar:
    def __init__(self, scale):
        self.settings = BossHealthSettings

        self.offset_x, self.offset_y = scale((
                self.settings.OFFSET_X,
                self.settings.OFFSET_Y,
            ))

        self.frame = self.load_image(self.settings.FRAME_PATH)
        self.fill = self.load_image(self.settings.FILL_PATH)
        
        original_width, original_height = self.frame.get_size()

        aspect_ratio = original_height / original_width

        width = self.settings.WIDTH
        height = round(width * aspect_ratio)

        self.size = scale((width, height))

        self.surface = pygame.Surface(
            self.frame.get_size(),
            pygame.SRCALPHA,
        )

        self.reset()

    def load_image(self, path):
        root = ROOT_DIR
        path = root / path

        return pygame.image.load(str(path))

    def reset(self):
        self.boss = None
        self.hide_timer = 0.0
        self.opacity = 0.0

    def register_hit(self, boss):
        if not boss.is_boss:
            return

        self.boss = boss
        self.hide_timer = self.settings.HIDE_DELAY

    def update(self, dt):
        if self.boss is None:
            return

        engaged = not self.boss.dead and self.boss.behaviour.state in (
            "chase",
            "attack",
        )

        if engaged:
            self.hide_timer = self.settings.HIDE_DELAY
        else:
            self.hide_timer = max(0.0, self.hide_timer - dt)

        if self.boss.dead:
            self.hide_timer = 0.0

        step = dt / self.settings.FADE_DURATION

        if self.hide_timer > 0.0:
            self.opacity = min(1.0, self.opacity + step)
        else:
            self.opacity = max(0.0, self.opacity - step)

            if self.opacity == 0.0:
                self.reset()

    def render(self, canvas):
        if self.boss is None or self.opacity == 0.0:
            return

        progress = self.boss.health / self.boss.max_health
        progress = max(0.0, min(1.0, progress))

        percentage = round(progress * 100)

        start_x = self.settings.FILL_START_X
        end_x = self.settings.FILL_END_X

        fill_width = end_x - start_x
        visible_width = round(fill_width * percentage / 100)

        self.surface.fill((0, 0, 0, 0))

        if visible_width > 0:
            source_rect = pygame.Rect(
                start_x,
                0,
                visible_width,
                self.fill.get_height(),
            )

            self.surface.blit(
                self.fill,
                (start_x, 0),
                source_rect,
            )

        self.surface.blit(self.frame, (0, 0))

        image = pygame.transform.scale(self.surface, self.size)
        image.set_alpha(round(self.opacity * 255))

        x = (canvas.get_width() - image.get_width()) // 2
        x += self.offset_x

        canvas.blit(image, (x, self.offset_y))

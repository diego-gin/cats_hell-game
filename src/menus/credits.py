import json
from pathlib import Path

import pygame

from settings import ROOT_DIR, CreditsSettings


class Credits:
    def __init__(self):
        self.settings = CreditsSettings

        self.title_font = pygame.font.Font(None, self.settings.TITLE_FONT_SIZE)
        self.heading_font = pygame.font.Font(None, self.settings.HEADING_FONT_SIZE)
        self.text_font = pygame.font.Font(None, self.settings.TEXT_FONT_SIZE)

        self.content = self.load_content()

        self.position_y = 0.0
        self.fade_time = 0.0
        self.fade_in_time = 0.0

        self.exiting = False
        self.finished = False

    def load_content(self):
        root = ROOT_DIR
        path = root / "data" / "credits.json"

        with path.open(encoding="utf-8") as file:
            data = json.load(file)

        lines = []

        lines.append(
            (
                data["title"],
                self.title_font,
                self.settings.TITLE_COLOR,
            )
        )

        lines.append(
            (
                data["message"],
                self.text_font,
                self.settings.TEXT_COLOR,
            )
        )

        for section in data["sections"]:
            lines.append(None)

            lines.append(
                (
                    section["title"],
                    self.heading_font,
                    self.settings.HEADING_COLOR,
                )
            )

            for line in section["lines"]:
                lines.append(
                    (
                        line,
                        self.text_font,
                        self.settings.TEXT_COLOR,
                    )
                )

        return lines

    def start(self, canvas_height):
        self.position_y = float(canvas_height)
        self.fade_time = 0.0
        self.exiting = False
        self.finished = False

    def start_exit(self):
        self.exiting = True

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.start_exit()

    def get_content_height(self):
        height = 0

        for line in self.content:
            if line is None:
                height += self.settings.SECTION_SPACING
                continue

            _, font, _ = line

            height += font.get_height()
            height += self.settings.LINE_SPACING

        return height

    def update(self, dt):
        self.fade_in_time = min(
            self.fade_in_time + dt,
            self.settings.FADE_IN_DURATION,
        )

        self.position_y -= self.settings.SCROLL_SPEED * dt

        if self.position_y + self.get_content_height() < 0:
            self.start_exit()

        if self.exiting:
            self.fade_time += dt

            if self.fade_time >= self.settings.FADE_DURATION:
                self.finished = True

    def render(self, canvas):
        canvas.fill((0, 0, 0))

        width, _ = canvas.get_size()
        y = self.position_y

        progress = self.fade_in_time / self.settings.FADE_IN_DURATION
        opacity = int(255 * progress)

        if self.exiting:
            progress = min(
                self.fade_time / self.settings.FADE_DURATION,
                1.0,
            )

            opacity = int(255 * (1.0 - progress))

        for line in self.content:
            if line is None:
                y += self.settings.SECTION_SPACING
                continue

            text, font, color = line

            surface = font.render(text, False, color)
            surface.set_alpha(opacity)

            rect = surface.get_rect(midtop=(width // 2, round(y)))

            canvas.blit(surface, rect)

            y += font.get_height()
            y += self.settings.LINE_SPACING

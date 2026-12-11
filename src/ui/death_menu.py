
import pygame

from settings import MenuSettings
from .navigation import Navigation


class DeathMenu:
    def __init__(self, play_sound):
        self.settings = MenuSettings.Death

        self.title_font = pygame.font.Font(
            "assets/fonts/ChainsawCarnage.ttf",
            self.settings.TITLE_FONT_SIZE,
        )

        self.title = self.title_font.render(
            "YOU ARE DEAD",
            True,
            self.settings.TITLE_COLOR,
        )

        self.navigation = Navigation(
            ("PLAY AGAIN", "EXIT TO MAIN MENU"),
            self.settings,
            play_sound,
        )


    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(event, mouse_position)


    def render_fade(self, canvas, fade_time):
        progress = fade_time / self.settings.FADE_DURATION
        opacity = self.settings.FADE_OPACITY * progress

        alpha = int(255 * opacity)

        canvas.fill((0, 0, 0, alpha))


    def render(self, canvas, fade_time, active):
        self.render_fade(canvas, fade_time)

        if not active:
            return

        width, height = canvas.get_size()

        position_y = int(height * self.settings.TITLE_POSITION_Y)

        title_rect = self.title.get_rect(
            center=(width // 2, position_y)
        )

        canvas.blit(self.title, title_rect)

        self.navigation.render(canvas)
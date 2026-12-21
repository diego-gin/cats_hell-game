import pygame

from settings import MenuSettings

from ui.menu_layout import MenuLayout
from ui.navigation import Navigation


class DeathMenu:
    def __init__(self, play_sound):
        self.settings = MenuSettings.Death
        self.layout = MenuLayout(self.settings)

        font = pygame.font.Font(
            "assets/fonts/ChainsawCarnage.ttf",
            self.settings.TITLE_FONT_SIZE,
        )

        self.title = font.render(
            "YOU ARE DEAD",
            True,
            self.settings.TITLE_COLOR,
        )

        self.title_rect = self.title.get_rect(center=self.layout.title_position)

        options = ("PLAY AGAIN", "EXIT TO MAIN MENU")

        positions = self.layout.get_button_positions(options, "EXIT TO MAIN MENU")

        self.navigation = Navigation(
            options,
            self.settings,
            play_sound,
            positions,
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

        canvas.blit(self.title, self.title_rect)
        self.navigation.render(canvas)

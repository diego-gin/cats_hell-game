import pygame

from settings import GameSettings, MenuSettings
from debug.settings import DebugSettings

from ui.menu_layout import MenuLayout
from ui.navigation import Navigation


class Menu:
    def __init__(self, play_sound):
        self.settings = MenuSettings.Main
        self.play_sound = play_sound
        self.layout = MenuLayout(self.settings)

        font = pygame.font.Font(None, self.settings.TITLE_FONT_SIZE)

        self.title = font.render(
            GameSettings.TITLE,
            False,
            self.settings.TITLE_COLOR,
        )

        self.title_rect = self.title.get_rect(center=self.layout.title_position)

        self.configure()

    def configure(self, can_resume=False):
        options = []

        if can_resume:
            options.append("RESUME GAME")

        options.extend(("NEW GAME", "OPTIONS", "CONTROLS"))

        if DebugSettings.ENABLED:
            options.append("TEST ARENA")

        options.extend(("CREDITS", "EXIT"))

        positions = self.layout.get_button_positions(options, "EXIT")

        self.navigation = Navigation(
            options,
            self.settings,
            self.play_sound,
            positions,
        )

    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(
            event,
            mouse_position,
        )

    def render(self, canvas):
        canvas.fill(self.settings.BACKGROUND_COLOR)
        canvas.blit(self.title, self.title_rect)
        self.navigation.render(canvas)

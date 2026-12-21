import pygame

from settings import MenuSettings, DisplaySettings

from ui.menu_layout import MenuLayout
from ui.navigation import Navigation


class PauseMenu:
    def __init__(self, play_sound):
        self.settings = MenuSettings.Pause
        self.layout = MenuLayout(self.settings)

        font = pygame.font.Font(None, self.settings.TITLE_FONT_SIZE)

        self.title = font.render(
            "GAME PAUSED",
            False,
            self.settings.TITLE_COLOR,
        )

        self.title_rect = self.title.get_rect(center=self.layout.title_position)

        options = ("RESUME GAME", "EXIT TO MAIN MENU")

        positions = self.layout.get_button_positions(options, "EXIT TO MAIN MENU")

        self.navigation = Navigation(
            options,
            self.settings,
            play_sound,
            positions,
        )

        self.overlay = pygame.Surface(
            DisplaySettings.INTERNAL_RESOLUTION,
            pygame.SRCALPHA,
        )

        self.overlay.fill(self.settings.OVERLAY_COLOR)

        panel = self.layout.get_panel_rect(self.settings.PANEL_SIZE)

        pygame.draw.rect(self.overlay, self.settings.PANEL_COLOR, panel)

        pygame.draw.rect(self.overlay, self.settings.BORDER_COLOR, panel, 1)

        self.overlay.blit(self.title, self.title_rect)

    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(event, mouse_position)

    def render(self, canvas):
        canvas.blit(self.overlay, (0, 0))
        self.navigation.render(canvas)


import pygame

from settings import (
    INTERNAL_SIZE,
    MENU_FONT_SIZE,
    MENU_TEXT_COLOR,
    MENU_HOVER_COLOR,
    PAUSE_OVERLAY_COLOR,
    PAUSE_PANEL_COLOR,
    PAUSE_BORDER_COLOR,
    PAUSE_PANEL_SIZE,
    PAUSE_TITLE_FONT_SIZE,
)

from .navigation import Navigation


class PauseMenu:
    def __init__(self):
        self.font = pygame.font.Font(None, MENU_FONT_SIZE)

        self.title_font = pygame.font.Font(None, PAUSE_TITLE_FONT_SIZE)

        self.navigation = Navigation((
            "RESUME GAME",
            "EXIT TO MAIN MENU",
        ))

        self.overlay = pygame.Surface(
            INTERNAL_SIZE,
            pygame.SRCALPHA
        )

        self.overlay.fill(PAUSE_OVERLAY_COLOR)


    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(
            event, mouse_position
        )


    def render(self, canvas):
        width, height = INTERNAL_SIZE

        center_x = width // 2
        center_y = height // 2

        canvas.blit(self.overlay, (0, 0))

        panel = pygame.Rect(
            (0, 0), PAUSE_PANEL_SIZE
        )

        panel.center = (center_x, center_y)

        pygame.draw.rect(
            canvas, PAUSE_PANEL_COLOR, panel
        )

        pygame.draw.rect(
            canvas, PAUSE_BORDER_COLOR, panel, 1
        )

        title = self.title_font.render(
            "GAME PAUSED", False, MENU_TEXT_COLOR
        )

        title_rect = title.get_rect(
            center=(center_x, panel.top + 40)
        )

        canvas.blit(title, title_rect)

        self.navigation.rects.clear()

        start_y = center_y + 10
        spacing = 35

        for index, option in enumerate(self.navigation.options):
            color = MENU_TEXT_COLOR

            if index == self.navigation.selected:
                color = MENU_HOVER_COLOR

            text = self.font.render(option, False, color)

            position_y = start_y + index * spacing

            rect = text.get_rect(
                center=(center_x, position_y)
            )

            self.navigation.rects.append(rect)

            canvas.blit(text, rect)
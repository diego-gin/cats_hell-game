
import pygame

from settings import (
    INTERNAL_SIZE,
    MENU_FONT_SIZE,
    MENU_TEXT_COLOR,
    MENU_HOVER_COLOR,
)

from .navigation import Navigation


class Menu:
    def __init__(self):
        self.font = pygame.font.Font(None, MENU_FONT_SIZE)

        self.navigation = Navigation(("PLAY", "EXIT"))


    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(
            event,
            mouse_position
        )


    def render(self, canvas):
        width, height = INTERNAL_SIZE

        center_x = width // 2
        start_y = height // 2
        spacing = 30

        self.navigation.rects.clear()

        for index, option in enumerate(self.navigation.options):
            color = MENU_TEXT_COLOR

            if index == self.navigation.selected:
                color = MENU_HOVER_COLOR

            text = self.font.render(option, False, color)

            position_y = start_y + index * spacing

            rect = text.get_rect(center=(center_x, position_y))

            self.navigation.rects.append(rect)

            canvas.blit(text, rect)
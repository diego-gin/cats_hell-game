
import pygame

from settings import (
    INTERNAL_SIZE,
    MENU_FONT_SIZE,
    MENU_TEXT_COLOR,
    MENU_HOVER_COLOR,
)


class Menu:
    def __init__(self):
        self.font = pygame.font.Font(None, MENU_FONT_SIZE)

        self.options = ("PLAY", "EXIT")
        self.selected = 0

    def handle_event(self, event):
        if event.type != pygame.KEYDOWN:
            return None

        if event.key == pygame.K_UP:
            self.selected = (self.selected - 1) % len(self.options)

        elif event.key == pygame.K_DOWN:
            self.selected = (self.selected + 1) % len(self.options)

        elif event.key == pygame.K_RETURN:
            return self.options[self.selected]

        return None

    def render(self, canvas):
        width, height = INTERNAL_SIZE

        center_x = width // 2
        start_y = height // 2
        spacing = 30

        for index, option in enumerate(self.options):
            color = MENU_TEXT_COLOR

            if index == self.selected:
                color = MENU_HOVER_COLOR

            text = self.font.render(option, False, color)

            position_y = start_y + index * spacing
            rect = text.get_rect(center=(center_x, position_y))

            canvas.blit(text, rect)
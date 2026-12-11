
import pygame

from settings import DisplaySettings
from .button import Button


class Navigation:
    def __init__(self, options, settings, play_sound):
        self.selected = 0
        self.buttons = []

        font = pygame.font.Font(None, settings.BUTTON_SIZE)

        width, height = DisplaySettings.INTERNAL_SIZE

        center_x = width // 2
        start_y = int(height * settings.BUTTON_POSITION_Y)

        for index, option in enumerate(options):
            position_y = start_y + index * settings.BUTTON_SPACING

            button = Button(
                option,
                font,
                settings,
                (center_x, position_y),
                play_sound,
            )

            self.buttons.append(button)

        self.buttons[0].selected = True


    def select(self, index):
        if index == self.selected:
            return

        self.buttons[self.selected].set_selected(False)

        self.selected = index

        self.buttons[self.selected].set_selected(True)


    def handle_event(self, event, mouse_position):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                index = (self.selected - 1) % len(self.buttons)
                self.select(index)

            elif event.key == pygame.K_DOWN:
                index = (self.selected + 1) % len(self.buttons)
                self.select(index)

            elif event.key == pygame.K_RETURN:
                return self.buttons[self.selected].confirm()

        elif event.type == pygame.MOUSEMOTION:
            if mouse_position is not None:
                for index, button in enumerate(self.buttons):
                    if button.rect.collidepoint(mouse_position):
                        self.select(index)
                        break

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1 and mouse_position is not None:
                for index, button in enumerate(self.buttons):
                    if button.rect.collidepoint(mouse_position):
                        self.select(index)
                        return button.confirm()

        return None


    def render(self, canvas):
        for button in self.buttons:
            button.render(canvas)
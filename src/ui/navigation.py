import pygame

from .button import Button


class Navigation:
    def __init__(self, options, settings, play_sound, positions):
        self.selected = 0
        self.hovered = None

        font = pygame.font.Font(None, settings.BUTTON_SIZE)

        self.buttons = [
            Button(option, font, settings, position, play_sound)
            for option, position in zip(options, positions, strict=True)
        ]

        self.buttons[0].selected = True

    def select(self, index):
        if index == self.selected:
            return

        self.buttons[self.selected].set_selected(False)

        self.selected = index

        self.buttons[self.selected].set_selected(True)

    def get_hovered_index(self, mouse_position):
        if mouse_position is None:
            return None

        for index, button in enumerate(self.buttons):
            if button.rect.collidepoint(mouse_position):
                return index

        return None

    def handle_event(self, event, mouse_position):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.select((self.selected - 1) % len(self.buttons))

            elif event.key == pygame.K_DOWN:
                self.select((self.selected + 1) % len(self.buttons))

            elif event.key == pygame.K_RETURN:
                return self.buttons[self.selected].confirm()

        elif event.type == pygame.MOUSEMOTION:
            hovered = self.get_hovered_index(mouse_position)

            if hovered is not None and hovered != self.hovered:
                if hovered == self.selected:
                    self.buttons[hovered].play_sound("hover")
                else:
                    self.select(hovered)

            self.hovered = hovered

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                index = self.get_hovered_index(mouse_position)

                if index is not None:
                    self.select(index)
                    return self.buttons[index].confirm()

        return None

    def render(self, canvas):
        for button in self.buttons:
            button.render(canvas)

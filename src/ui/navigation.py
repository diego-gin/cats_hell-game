
import pygame


class Navigation:
    def __init__(self, options):
        self.options = options
        self.selected = 0
        self.rects = []


    def handle_event(self, event, mouse_position):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected -= 1
                self.selected %= len(self.options)

            elif event.key == pygame.K_DOWN:
                self.selected += 1
                self.selected %= len(self.options)

            elif event.key == pygame.K_RETURN:
                return self.options[self.selected]

        elif event.type == pygame.MOUSEMOTION:
            for index, rect in enumerate(self.rects):
                if rect.collidepoint(mouse_position):
                    self.selected = index
                    break

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                for index, rect in enumerate(self.rects):
                    if rect.collidepoint(mouse_position):
                        self.selected = index
                        return self.options[index]

        return None
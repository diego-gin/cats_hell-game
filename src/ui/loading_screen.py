import pygame

from settings import LoadingSettings


class LoadingScreen:
    def __init__(self):
        font = pygame.font.Font(
            None,
            LoadingSettings.FONT_SIZE,
        )

        self.text = font.render(
            "LOADING...",
            True,
            LoadingSettings.TEXT_COLOR,
        )

    def render(self, canvas):
        canvas.fill(LoadingSettings.BACKGROUND_COLOR)

        center = canvas.get_rect().center
        text_rect = self.text.get_rect(center=center)

        canvas.blit(self.text, text_rect)
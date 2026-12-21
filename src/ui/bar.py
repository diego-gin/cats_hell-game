import pygame

from settings import HUDSettings


def render_bar(canvas, rect, progress):
    progress = max(0.0, min(1.0, progress))

    pygame.draw.rect(
        canvas,
        HUDSettings.STAMINA_BACKGROUND_COLOR,
        rect,
    )

    fill_rect = rect.copy()
    fill_rect.width = round(rect.width * progress)

    pygame.draw.rect(
        canvas,
        HUDSettings.COLOR,
        fill_rect,
    )

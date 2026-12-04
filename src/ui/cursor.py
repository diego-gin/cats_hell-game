
import pygame

from pathlib import Path

from settings import (
    CURSOR_PATH,
    CURSOR_SIZE,
    CURSOR_HOTSPOT,
)


def load_cursor():
    directory = Path(__file__).resolve().parents[2]
    path = directory / CURSOR_PATH

    if not path.is_file():
        return

    image = pygame.image.load(str(path))

    image = pygame.transform.scale(
        image, CURSOR_SIZE
    )

    cursor = pygame.cursors.Cursor(
        CURSOR_HOTSPOT, image
    )

    pygame.mouse.set_cursor(cursor)

import pygame

from pathlib import Path

from settings import UISettings


def load_cursor():
    directory = Path(__file__).resolve().parents[2]
    path = directory / UISettings.CURSOR_PATH

    if not path.is_file():
        return

    image = pygame.image.load(str(path))

    image = pygame.transform.scale(
        image, UISettings.CURSOR_SIZE
    )

    cursor = pygame.cursors.Cursor(
        UISettings.CURSOR_HOTSPOT, image
    )

    pygame.mouse.set_cursor(cursor)
import pygame

from settings import ROOT_DIR, UISettings


def load_cursor():
    directory = ROOT_DIR
    path = directory / UISettings.CURSOR_PATH

    if not path.is_file():
        return

    image = pygame.image.load(str(path))

    image = pygame.transform.scale(image, UISettings.CURSOR_SIZE)

    cursor = pygame.cursors.Cursor(UISettings.CURSOR_HOTSPOT, image)

    pygame.mouse.set_cursor(cursor)
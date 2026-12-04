
import json
import moderngl
import pygame

from pathlib import Path


def load_texture(context, path):
    image = pygame.image.load(str(path))

    size = image.get_size()
    data = pygame.image.tobytes(image, "RGB", True)

    texture = context.texture(size, 3, data, alignment=1)

    texture.build_mipmaps()

    texture.filter = (moderngl.NEAREST_MIPMAP_LINEAR, moderngl.NEAREST,)

    texture.repeat_x = True
    texture.repeat_y = True

    return texture


def load_texture_settings():
    directory = Path(__file__).resolve().parents[2]
    path = directory / "data" / "textures.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def load_world_textures(context, texture_settings):
    directory = Path(__file__).resolve().parents[2]
    directory = directory / "assets" / "textures"

    textures = {}

    for name, settings in texture_settings.items():
        path = directory / settings["texture"]

        textures[name] = load_texture(context, path)

    return textures
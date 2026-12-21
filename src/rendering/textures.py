import moderngl
import pygame


def create_texture(context, image):
    size = image.get_size()
    data = pygame.image.tobytes(image, "RGB", True)

    texture = context.texture(size, 3, data, alignment=1)

    texture.build_mipmaps()

    texture.filter = (
        moderngl.NEAREST_MIPMAP_LINEAR,
        moderngl.NEAREST,
    )

    texture.repeat_x = True
    texture.repeat_y = True

    return texture


def load_texture(context, path):
    image = pygame.image.load(str(path))

    return create_texture(context, image)


def load_embedded_texture(context, image):
    image = image.convert("RGB")

    surface = pygame.image.frombytes(
        image.tobytes(),
        image.size,
        "RGB",
    )

    return create_texture(context, surface)

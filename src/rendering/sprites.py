
import math, pygame, moderngl
import numpy as np


def load_sprite_texture(context, path):
    image = pygame.image.load(str(path))

    size = image.get_size()
    data = pygame.image.tobytes(image, "RGBA", True)

    texture = context.texture(size, 4, data)

    texture.filter = (
        moderngl.NEAREST,
        moderngl.NEAREST,
    )

    texture.repeat_x = False
    texture.repeat_y = False

    return texture


def create_billboard(position, camera_angle, size, frame):
    x, y, z = position
    width, height = size

    left, top, right, bottom = frame["bounds"]

    left_offset = (left - 0.5) * width
    right_offset = (right - 0.5) * width

    bottom_z = z + (1.0 - bottom) * height
    top_z = z + (1.0 - top) * height

    right_x = -math.sin(camera_angle)
    right_y = math.cos(camera_angle)

    left_x = x + right_x * left_offset
    left_y = y + right_y * left_offset

    right_x_position = x + right_x * right_offset
    right_y_position = y + right_y * right_offset

    bottom_left = (left_x, left_y, bottom_z)
    bottom_right = (right_x_position, right_y_position, bottom_z)

    top_left = (left_x, left_y, top_z)
    top_right = (right_x_position, right_y_position, top_z)

    u_min, v_min, u_max, v_max = frame["uv"]

    a = (*bottom_left, u_min, v_min)
    b = (*bottom_right, u_max, v_min)
    c = (*top_right, u_max, v_max)
    d = (*top_left, u_min, v_max)

    vertices = [a, b, c, a, c, d]

    return np.array(vertices, dtype="f4")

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


def calculate_billboard_tilt(position, camera_position, max_tilt):
    x, y, z = position
    camera_x, camera_y, camera_z = camera_position

    dx = camera_x - x
    dy = camera_y - y
    dz = camera_z - z

    horizontal_distance = math.hypot(dx, dy)

    tilt = math.atan2(dz, horizontal_distance)
    maximum = math.radians(max_tilt)

    return max(0.0, min(tilt, maximum))


def create_billboard(position, camera_angle, size, frame, tilt=0.0, offset_x=0.0):
    x, y, z = position
    width, height = size

    left, top, right, bottom = frame["bounds"]

    left_offset = (left - 0.5 + offset_x) * width
    right_offset = (right - 0.5 + offset_x) * width

    bottom_height = (1.0 - bottom) * height
    top_height = (1.0 - top) * height

    right_x = -math.sin(camera_angle)
    right_y = math.cos(camera_angle)

    up_x = math.cos(camera_angle) * math.sin(tilt)
    up_y = math.sin(camera_angle) * math.sin(tilt)
    up_z = math.cos(tilt)

    left_x = x + right_x * left_offset
    left_y = y + right_y * left_offset

    right_x_position = x + right_x * right_offset
    right_y_position = y + right_y * right_offset

    bottom_left = (
        left_x + up_x * bottom_height,
        left_y + up_y * bottom_height,
        z + up_z * bottom_height,
    )

    bottom_right = (
        right_x_position + up_x * bottom_height,
        right_y_position + up_y * bottom_height,
        z + up_z * bottom_height,
    )

    top_left = (
        left_x + up_x * top_height,
        left_y + up_y * top_height,
        z + up_z * top_height,
    )

    top_right = (
        right_x_position + up_x * top_height,
        right_y_position + up_y * top_height,
        z + up_z * top_height,
    )

    u_min, v_min, u_max, v_max = frame["uv"]

    a = (*bottom_left, u_min, v_min)
    b = (*bottom_right, u_max, v_min)
    c = (*top_right, u_max, v_max)
    d = (*top_left, u_min, v_max)

    vertices = [a, b, c, a, c, d]

    return np.array(vertices, dtype="f4")
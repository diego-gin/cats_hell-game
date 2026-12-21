import math

import moderngl
import numpy as np
import pygame


def load_sprite_texture(context, path, smooth=False):
    image = pygame.image.load(str(path))

    size = image.get_size()
    data = pygame.image.tobytes(image, "RGBA", True)

    texture = context.texture(size, 4, data)

    if smooth:
        texture.filter = (
            moderngl.LINEAR,
            moderngl.LINEAR,
        )
    else:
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

    horizontal_distance = math.hypot(dx, dz)

    tilt = math.atan2(dy, horizontal_distance)
    maximum = math.radians(max_tilt)

    return max(0.0, min(tilt, maximum))


def calculate_center_pivot(frame):
    left, _, right, _ = frame["bounds"]

    center = (left + right) / 2.0

    return 0.5 - center


def create_billboard(position, camera_angle, size, frame, tilt=0.0, offset_x=0.0):
    x, y, z = position
    width, height = size

    left, top, right, bottom = frame["bounds"]

    left_offset = (left - 0.5 + offset_x) * width
    right_offset = (right - 0.5 + offset_x) * width

    bottom_height = (1.0 - bottom) * height
    top_height = (1.0 - top) * height

    right_x = math.cos(camera_angle)
    right_z = -math.sin(camera_angle)

    up_x = -math.sin(camera_angle) * math.sin(tilt)
    up_y = math.cos(tilt)
    up_z = -math.cos(camera_angle) * math.sin(tilt)

    left_x = x + right_x * left_offset
    left_z = z + right_z * left_offset

    right_x_position = x + right_x * right_offset
    right_z_position = z + right_z * right_offset

    bottom_left = (
        left_x + up_x * bottom_height,
        y + up_y * bottom_height,
        left_z + up_z * bottom_height,
    )

    bottom_right = (
        right_x_position + up_x * bottom_height,
        y + up_y * bottom_height,
        right_z_position + up_z * bottom_height,
    )

    top_left = (
        left_x + up_x * top_height,
        y + up_y * top_height,
        left_z + up_z * top_height,
    )

    top_right = (
        right_x_position + up_x * top_height,
        y + up_y * top_height,
        right_z_position + up_z * top_height,
    )

    u_min, v_min, u_max, v_max = frame["uv"]

    a = (*bottom_left, u_min, v_min)
    b = (*bottom_right, u_max, v_min)
    c = (*top_right, u_max, v_max)
    d = (*top_left, u_min, v_max)

    vertices = [a, b, c, a, c, d]

    return np.array(vertices, dtype="f4")


def create_effect_billboard(position, size, rotation, view):
    center = np.asarray(position, dtype="f4")

    right = view[0, :3]
    up = view[1, :3]

    cosine = math.cos(rotation)
    sine = math.sin(rotation)

    rotated_right = right * cosine + up * sine
    rotated_up = up * cosine - right * sine

    half_size = size / 2.0

    horizontal = rotated_right * half_size
    vertical = rotated_up * half_size

    bottom_left = center - horizontal - vertical
    bottom_right = center + horizontal - vertical
    top_right = center + horizontal + vertical
    top_left = center - horizontal + vertical

    a = (*bottom_left, 0.0, 0.0)
    b = (*bottom_right, 1.0, 0.0)
    c = (*top_right, 1.0, 1.0)
    d = (*top_left, 0.0, 1.0)

    return np.array(
        [a, b, c, a, c, d],
        dtype="f4",
    )


def get_billboard_point(vertices, frame, point):
    left, top, right, bottom = frame["bounds"]
    x, y = point

    horizontal = (x - left) / (right - left)
    vertical = (bottom - y) / (bottom - top)

    origin = vertices[0, :3]

    right_vector = vertices[1, :3] - origin
    up_vector = vertices[5, :3] - origin

    return origin + right_vector * horizontal + up_vector * vertical

import math

import numpy as np


def perspective(fov, aspect, near, far):
    half_fov = math.radians(fov / 2)

    scale_x = 1 / math.tan(half_fov)
    scale_y = scale_x * aspect

    depth_scale = (far + near) / (near - far)
    depth_offset = (2 * far * near) / (near - far)

    return np.array(
        [
            [scale_x, 0, 0, 0],
            [0, scale_y, 0, 0],
            [0, 0, depth_scale, depth_offset],
            [0, 0, -1, 0],
        ],
        dtype="f4",
    )


def view_matrix(position, angle, pitch):
    pitch = math.radians(pitch)

    cos_angle = math.cos(angle)
    sin_angle = math.sin(angle)

    cos_pitch = math.cos(pitch)
    sin_pitch = math.sin(pitch)

    forward = np.array(
        [
            -sin_angle * cos_pitch,
            sin_pitch,
            -cos_angle * cos_pitch,
        ],
        dtype="f4",
    )

    right = np.array(
        [
            cos_angle,
            0,
            -sin_angle,
        ],
        dtype="f4",
    )

    up = np.cross(right, forward)

    eye = np.array(position, dtype="f4")

    right_offset = -np.dot(right, eye)
    up_offset = -np.dot(up, eye)
    forward_offset = np.dot(forward, eye)

    return np.array(
        [
            [*right, right_offset],
            [*up, up_offset],
            [*-forward, forward_offset],
            [0, 0, 0, 1],
        ],
        dtype="f4",
    )

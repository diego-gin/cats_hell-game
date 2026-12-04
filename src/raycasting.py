
import math

from settings import MAX_DEPTH


def cast_ray(position, direction, get_height, contains):
    x, y = position
    dx, dy = direction

    map_x = math.floor(x)
    map_y = math.floor(y)

    delta_x = abs(1 / dx) if dx != 0 else math.inf
    delta_y = abs(1 / dy) if dy != 0 else math.inf

    if dx < 0:
        step_x = -1
        side_x = (x - map_x) * delta_x
    else:
        step_x = 1
        side_x = (map_x + 1 - x) * delta_x

    if dy < 0:
        step_y = -1
        side_y = (y - map_y) * delta_y
    else:
        step_y = 1
        side_y = (map_y + 1 - y) * delta_y

    segments = []

    current_height = get_height(map_x, map_y)
    entry_distance = 0.0
    entry_side = 0

    while True:
        if side_x < side_y:
            distance = side_x
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            distance = side_y
            side_y += delta_y
            map_y += step_y
            side = 1

        outside = not contains(map_x, map_y)
        reached_limit = distance >= MAX_DEPTH

        if outside or reached_limit:
            exit_distance = min(distance, MAX_DEPTH)

            segments.append((
                entry_distance,
                exit_distance,
                entry_side,
                current_height,
            ))

            break

        next_height = get_height(map_x, map_y)

        if next_height != current_height:
            segments.append((
                entry_distance,
                distance,
                entry_side,
                current_height,
            ))

            entry_distance = distance
            entry_side = side
            current_height = next_height

    return segments
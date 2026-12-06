
import numpy as np

from .triangulation import triangulate


def create_quad(a, b, c, d, width, height):
    a = (*a, 0, 0)
    b = (*b, width, 0)
    c = (*c, width, height)
    d = (*d, 0, height)

    return [
        a, b, c,
        a, c, d,
    ]


def create_walls(polygon, height):
    walls = []

    previous = polygon[-1]

    for current in polygon:
        width = previous.distance_to(current)

        a = (*previous, 0)
        b = (*current, 0)
        c = (*current, height)
        d = (*previous, height)

        wall = create_quad(
            a, b, c, d, width, height
        )

        walls.extend(wall)

        previous = current

    return walls


def create_roof(polygon, height):
    roof = []

    triangles = triangulate(polygon)

    for triangle in triangles:
        for point in triangle:
            x, y = point

            vertex = (x, y, height, x, y)

            roof.append(vertex)

    return roof


def create_floor(width, height):
    return create_quad(
        (0, 0, 0),
        (width, 0, 0),
        (width, height, 0),
        (0, height, 0),
        width,
        height,
    )


def create_world_geometry(obstacles, width, height):
    walls = []
    roofs = []

    floor = create_floor(width, height)

    for obstacle in obstacles:
        polygon = obstacle["polygon"]
        obstacle_height = obstacle["height"]

        obstacle_walls = create_walls(polygon, obstacle_height)

        obstacle_roof = create_roof(polygon, obstacle_height)

        walls.extend(obstacle_walls)
        roofs.extend(obstacle_roof)

    return {
        "wall": np.array(walls, dtype="f4"),
        "floor": np.array(floor, dtype="f4"),
        "roof": np.array(roofs, dtype="f4"),
    }
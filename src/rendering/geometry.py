
import numpy as np


def create_quad(a, b, c, d, width, height):
    a = (*a, 0, 0)
    b = (*b, width, 0)
    c = (*c, width, height)
    d = (*d, 0, height)

    return [
        a, b, c,
        a, c, d,
    ]


def create_block(x, y, height):
    a = (x, y, 0)
    b = (x + 1, y, 0)
    c = (x + 1, y + 1, 0)
    d = (x, y + 1, 0)

    e = (x, y, height)
    f = (x + 1, y, height)
    g = (x + 1, y + 1, height)
    h = (x, y + 1, height)

    walls = []

    walls.extend(create_quad(a, b, f, e, 1, height))
    walls.extend(create_quad(b, c, g, f, 1, height))
    walls.extend(create_quad(c, d, h, g, 1, height))
    walls.extend(create_quad(d, a, e, h, 1, height))

    roof = create_quad(e, f, g, h, 1, 1)

    return walls, roof


def create_world_geometry(grid):
    walls = []
    roofs = []

    rows = len(grid)
    columns = len(grid[0])

    floor = create_quad(
        (0, 0, 0),
        (columns, 0, 0),
        (columns, rows, 0),
        (0, rows, 0),
        columns,
        rows,
    )

    for y, row in enumerate(grid):
        for x, height in enumerate(row):
            if height <= 0:
                continue

            block_walls, block_roof = create_block(x, y, height)

            walls.extend(block_walls)
            roofs.extend(block_roof)

    return {
        "wall": np.array(walls, dtype="f4"),
        "floor": np.array(floor, dtype="f4"),
        "roof": np.array(roofs, dtype="f4"),
    }
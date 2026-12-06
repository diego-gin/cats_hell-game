
def polygon_area(polygon):
    area = 0.0

    previous = polygon[-1]

    for current in polygon:
        area += previous.cross(current)
        previous = current

    return area / 2


def is_convex(a, b, c):
    first_edge = b - a
    second_edge = c - b

    return first_edge.cross(second_edge) > 0


def point_in_triangle(point, a, b, c):
    ab = b - a
    bc = c - b
    ca = a - c

    first = ab.cross(point - a)
    second = bc.cross(point - b)
    third = ca.cross(point - c)

    return (
        first >= 0
        and second >= 0
        and third >= 0
    )


def is_ear(a, b, c, vertices):
    if not is_convex(a, b, c):
        return False

    for point in vertices:
        if point in (a, b, c):
            continue

        if point_in_triangle(point, a, b, c):
            return False

    return True


def triangulate(polygon):
    vertices = list(polygon)
    triangles = []

    if len(vertices) < 3:
        raise ValueError("Invalid polygon")

    if polygon_area(vertices) < 0:
        vertices.reverse()

    while len(vertices) > 3:
        ear_found = False

        for index, current in enumerate(vertices):
            previous = vertices[index - 1]

            next_index = (index + 1) % len(vertices)
            following = vertices[next_index]

            if not is_ear(
                previous, current, following, vertices
            ):
                continue

            triangle = (previous, current, following)

            triangles.append(triangle)
            vertices.pop(index)

            ear_found = True
            break

        if not ear_found:
            raise ValueError("Unable to triangulate polygon")

    triangles.append(tuple(vertices))

    return triangles
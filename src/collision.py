
def closest_point_on_segment(point, start, end):
    segment = end - start
    length_squared = segment.length_squared()

    if length_squared == 0:
        return start

    offset = point - start

    projection = offset.dot(segment)
    projection /= length_squared

    projection = max(0.0, min(projection, 1.0))

    return start + segment * projection


def point_in_polygon(point, polygon):
    inside = False

    previous = polygon[-1]

    for current in polygon:
        crosses_y = (
            (current.y > point.y) !=
            (previous.y > point.y)
        )

        if crosses_y:
            height = previous.y - current.y
            width = previous.x - current.x

            offset_y = point.y - current.y

            intersection_x = current.x + (
                offset_y * width / height
            )

            if point.x < intersection_x:
                inside = not inside

        previous = current

    return inside


def circle_intersects_polygon(center, radius, polygon):
    if point_in_polygon(center, polygon):
        return True

    radius_squared = radius * radius

    previous = polygon[-1]

    for current in polygon:
        closest = closest_point_on_segment(
            center, previous, current
        )

        distance_squared = center.distance_squared_to(
            closest
        )

        if distance_squared < radius_squared:
            return True

        previous = current

    return False


def get_collision_correction(center, radius, polygon):
    closest_point = None
    minimum_distance = float("inf")

    previous = polygon[-1]

    for current in polygon:
        point = closest_point_on_segment(
            center, previous, current
        )

        distance = center.distance_squared_to(point)

        if distance < minimum_distance:
            minimum_distance = distance
            closest_point = point

        previous = current

    offset = center - closest_point
    distance = offset.length()

    if distance == 0:
        return None

    normal = offset / distance

    if point_in_polygon(center, polygon):
        normal = -normal
        penetration = radius + distance
    else:
        penetration = radius - distance

    if penetration <= 0:
        return None

    return normal * (penetration + 0.0001)
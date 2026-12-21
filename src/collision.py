import math
import numpy as np

from pygame import Vector2

from settings import PhysicsSettings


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
        crosses_y = (current.y > point.y) != (previous.y > point.y)

        if crosses_y:
            height = previous.y - current.y
            width = previous.x - current.x

            offset_y = point.y - current.y

            intersection_x = current.x + (offset_y * width / height)

            if point.x < intersection_x:
                inside = not inside

        previous = current

    return inside


def circle_intersects_polygon(center, radius, polygon):
    if point_in_polygon(center, polygon):
        return True

    closest = closest_polygon_point(center, polygon)
    return center.distance_squared_to(closest) < radius * radius


def closest_polygon_point(center, polygon):
    closest_point = None
    minimum_distance = math.inf
    previous = polygon[-1]

    for current in polygon:
        point = closest_point_on_segment(center, previous, current)
        distance = center.distance_squared_to(point)

        if distance < minimum_distance:
            minimum_distance = distance
            closest_point = point

        previous = current

    return closest_point


def get_collision_correction(center, radius, polygon, fallback_normal=None):
    if not polygon:
        return None

    closest_point = closest_polygon_point(center, polygon)
    offset = center - closest_point
    distance = offset.length()

    if distance == 0:
        if fallback_normal is None or fallback_normal.length_squared() == 0:
            return None

        normal = fallback_normal.normalize()
        penetration = radius

    elif point_in_polygon(center, polygon):
        normal = -offset / distance
        penetration = radius + distance

    else:
        normal = offset / distance
        penetration = radius - distance

    if penetration <= 0:
        return None

    return normal * (penetration + PhysicsSettings.COLLISION_EPSILON)


def get_circle_collision_correction(center, radius, other_center, other_radius):
    offset = center - other_center

    minimum_distance = radius + other_radius
    distance_squared = offset.length_squared()

    if distance_squared >= minimum_distance * minimum_distance:
        return None

    distance = math.sqrt(distance_squared)
    penetration = minimum_distance - distance

    if distance == 0:
        normal = Vector2(1.0, 0.0)
    else:
        normal = offset / distance

    correction = penetration + PhysicsSettings.COLLISION_EPSILON

    return normal * correction


def get_segment_intersection(start, end, edge_start, edge_end):
    direction = end - start
    edge = edge_end - edge_start

    denominator = direction.cross(edge)

    if abs(denominator) < PhysicsSettings.COLLISION_EPSILON:
        return None

    offset = edge_start - start

    t = offset.cross(edge) / denominator
    u = offset.cross(direction) / denominator

    if 0.0 <= t <= 1.0 and 0.0 <= u <= 1.0:
        return t

    return None


# Static collision geometry
def prepare_collision_geometry(objects):
    collision_meshes = []
    epsilon = PhysicsSettings.COLLISION_EPSILON
    minimum_normal_y = math.cos(math.radians(PhysicsSettings.MAX_SLOPE_ANGLE))

    for obj in objects:
        solid = obj.get("solid", obj["type"] in ("block", "floor"))

        if not solid:
            continue

        for mesh in obj["meshes"]:
            triangles = mesh["vertices"][mesh["faces"]]
            normals = np.cross(
                triangles[:, 1] - triangles[:, 0],
                triangles[:, 2] - triangles[:, 0],
            )
            lengths = np.linalg.norm(normals, axis=1)
            prepared = {
                "bounds": mesh["bounds"],
                "walkable": [],
                "blocking": [],
                "ceilings": [],
            }

            for triangle, normal, length in zip(triangles, normals, lengths):
                if length == 0:
                    continue

                normal = normal / length
                surface = {
                    "vertices": triangle,
                    "edge1": triangle[1] - triangle[0],
                    "edge2": triangle[2] - triangle[0],
                    "normal": normal,
                    "bounds": (triangle.min(axis=0), triangle.max(axis=0)),
                    "polygon": project_polygon(triangle),
                }

                if normal[1] >= minimum_normal_y:
                    prepared["walkable"].append(surface)
                else:
                    prepared["blocking"].append(surface)

                if normal[1] < -epsilon:
                    prepared["ceilings"].append(surface)

            prepared["surfaces"] = prepared["walkable"] + prepared["blocking"]

            collision_meshes.append(prepared)

    return collision_meshes


def intersects_bounds(position, radius, bounds, bottom=None, top=None):
    minimum, maximum = bounds
    min_x, min_y, min_z = minimum
    max_x, max_y, max_z = maximum

    return (
        position.x + radius >= min_x
        and position.x - radius <= max_x
        and position.y + radius >= min_z
        and position.y - radius <= max_z
        and (bottom is None or bottom <= max_y)
        and (top is None or top >= min_y)
    )


def get_vertical_surface_height(
    position,
    radius,
    minimum_height,
    maximum_height,
    collision_meshes,
    ceiling=False,
):
    result = None
    epsilon = PhysicsSettings.COLLISION_EPSILON
    group = "ceilings" if ceiling else "walkable"

    for mesh in collision_meshes:
        if not intersects_bounds(
            position,
            radius,
            mesh["bounds"],
            minimum_height - epsilon,
            maximum_height + epsilon,
        ):
            continue

        for surface in mesh[group]:
            if not intersects_bounds(
                position,
                radius,
                surface["bounds"],
                minimum_height - epsilon,
                maximum_height + epsilon,
            ):
                continue

            polygon = surface["polygon"]
            point = position

            if not point_in_polygon(position, polygon):
                point = closest_polygon_point(position, polygon)
                if position.distance_squared_to(point) > radius * radius:
                    continue

            nx, ny, nz = surface["normal"]
            x, y, z = surface["vertices"][0]
            height = y - (nx * (point.x - x) + nz * (point.y - z)) / ny

            if not minimum_height - epsilon <= height <= maximum_height + epsilon:
                continue

            if result is None:
                result = height
            elif ceiling:
                result = min(result, height)
            else:
                result = max(result, height)

    return result


def get_geometry_support_height(position, radius, maximum_height, collision_meshes):
    return get_vertical_surface_height(
        position, radius, -math.inf, maximum_height, collision_meshes
    )


def get_geometry_ceiling_height(
    position, radius, minimum_height, maximum_height, collision_meshes
):
    return get_vertical_surface_height(
        position, radius, minimum_height, maximum_height, collision_meshes, ceiling=True
    )


def clip_polygon_height(polygon, height, keep_above):
    if not polygon:
        return []

    clipped = []

    previous = polygon[-1]

    for current in polygon:
        previous_y = previous[1]
        current_y = current[1]

        if keep_above:
            previous_inside = previous_y >= height
            current_inside = current_y >= height
        else:
            previous_inside = previous_y <= height
            current_inside = current_y <= height

        if previous_inside != current_inside:
            difference = current - previous

            progress = (height - previous_y) / (current_y - previous_y)

            intersection = previous + difference * progress

            clipped.append(intersection)

        if current_inside:
            clipped.append(current)

        previous = current

    return clipped


def project_polygon(polygon):
    projected = []

    for vertex in polygon:
        x, _, z = vertex

        point = Vector2(x, z)

        if point not in projected:
            projected.append(point)

    return projected


def get_geometry_collision(position, radius, bottom, height, collision_meshes):
    epsilon = PhysicsSettings.COLLISION_EPSILON
    lower = bottom + epsilon
    upper = bottom + height - epsilon

    if lower > upper:
        return None

    for mesh in collision_meshes:
        if not intersects_bounds(position, radius, mesh["bounds"], lower, upper):
            continue

        for surface in mesh["blocking"]:
            if not intersects_bounds(position, radius, surface["bounds"], lower, upper):
                continue

            polygon = clip_polygon_height(list(surface["vertices"]), lower, True)
            polygon = clip_polygon_height(polygon, upper, False)
            if not polygon:
                continue

            projected = project_polygon(polygon)
            nx, _, nz = surface["normal"]
            correction = get_collision_correction(
                position, radius, projected, Vector2(nx, nz)
            )

            if correction is not None:
                return correction

    return None


def has_vertical_clearance(
    position,
    radius,
    bottom,
    current_height,
    target_height,
    collision_meshes,
):
    if target_height <= current_height:
        return True

    current_top = bottom + current_height
    target_top = bottom + target_height

    ceiling_height = get_geometry_ceiling_height(
        position,
        radius,
        current_top,
        target_top,
        collision_meshes,
    )

    if ceiling_height is not None:
        return False

    correction = get_geometry_collision(
        position,
        radius,
        bottom,
        target_height,
        collision_meshes,
    )

    return correction is None


def get_cylinder_collision_correction(
    position,
    radius,
    bottom,
    height,
    other_position,
    other_radius,
    other_bottom,
    other_height,
):
    if bottom >= other_bottom + other_height or bottom + height <= other_bottom:
        return None

    return get_circle_collision_correction(
        position, radius, other_position, other_radius
    )


def get_geometry_intersection(start, end, collision_meshes, first_hit=False,):
    origin = np.asarray(start, dtype=float)
    direction = np.asarray(end, dtype=float) - origin

    sx, sy, sz = origin
    dx, dy, dz = direction

    segment_min = np.minimum(start, end)
    segment_max = np.maximum(start, end)

    epsilon = PhysicsSettings.COLLISION_EPSILON

    closest_t = math.inf
    closest_normal = None

    for mesh in collision_meshes:
        minimum, maximum = mesh["bounds"]

        if (
            segment_max[0] < minimum[0]
            or segment_min[0] > maximum[0]
            or segment_max[1] < minimum[1]
            or segment_min[1] > maximum[1]
            or segment_max[2] < minimum[2]
            or segment_min[2] > maximum[2]
        ):
            continue

        surfaces = mesh["surfaces"]

        for surface in surfaces:
            minimum, maximum = surface["bounds"]

            if (
                segment_max[0] < minimum[0]
                or segment_min[0] > maximum[0]
                or segment_max[1] < minimum[1]
                or segment_min[1] > maximum[1]
                or segment_max[2] < minimum[2]
                or segment_min[2] > maximum[2]
            ):
                continue

            ax, ay, az = surface["vertices"][0]
            e1x, e1y, e1z = surface["edge1"]
            e2x, e2y, e2z = surface["edge2"]

            cx = dy * e2z - dz * e2y
            cy = dz * e2x - dx * e2z
            cz = dx * e2y - dy * e2x

            determinant = e1x * cx + e1y * cy + e1z * cz

            if abs(determinant) < epsilon:
                continue

            inverse = 1.0 / determinant

            ox = sx - ax
            oy = sy - ay
            oz = sz - az

            u = (ox * cx + oy * cy + oz * cz) * inverse

            if u < 0.0 or u > 1.0:
                continue

            cx = oy * e1z - oz * e1y
            cy = oz * e1x - ox * e1z
            cz = ox * e1y - oy * e1x

            v = (dx * cx + dy * cy + dz * cz) * inverse

            if v < 0.0 or u + v > 1.0:
                continue

            t = (e2x * cx + e2y * cy + e2z * cz) * inverse

            if epsilon < t <= 1.0:
                if first_hit:
                    if t < 1.0 - epsilon:
                        return True

                    continue

                if t < closest_t:
                    closest_t = t
                    closest_normal = surface["normal"]

    if first_hit:
        return False

    if closest_normal is None:
        return None

    position = origin + direction * closest_t

    return tuple(position), tuple(closest_normal)


def intersects_geometry(start, end, collision_meshes):
    return get_geometry_intersection(
        start,
        end,
        collision_meshes,
        first_hit=True,
    )

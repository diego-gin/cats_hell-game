import math
import numpy as np

from pygame import Vector2

from settings import PhysicsSettings


def calculate_contour_normal(face):
    edges = face - face[0]
    return np.cross(edges[:-1], edges[1:]).sum(axis=0)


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

    if penetration <= PhysicsSettings.COLLISION_EPSILON:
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


def prepare_surfaces(faces, two_sided=False, prop=False):
    epsilon = PhysicsSettings.COLLISION_EPSILON
    slope = math.cos(math.radians(PhysicsSettings.MAX_SLOPE_ANGLE))
    prepared = {
        key: [] for key in ("walkable", "blocking", "ceilings", "surfaces", "support")
    }

    for face in faces:
        normal = calculate_contour_normal(face)
        length = np.linalg.norm(normal)

        if length <= epsilon**2:
            continue

        normal /= length

        if two_sided and normal[1] < 0:
            normal = -normal

        axis = int(np.argmax(np.abs(normal)))
        surface = {
            "vertices": face,
            "normal": normal,
            "bounds": (face.min(axis=0), face.max(axis=0)),
            "polygon": project_polygon(face),
            "axis": axis,
            "ray_polygon": [Vector2(*point) for point in np.delete(face, axis, axis=1)],
        }

        prepared["surfaces"].append(surface)

        group = "walkable" if normal[1] >= slope else "blocking"

        prepared[group].append(surface)

        if group == "walkable" or (prop and normal[1] > epsilon):
            prepared["support"].append(surface)

        if normal[1] < -epsilon or (two_sided and normal[1] > epsilon):
            prepared["ceilings"].append(surface)

    return prepared


def prepare_cylinder(collider):
    center = np.asarray(collider["center"], dtype=float)
    basis = np.asarray(collider["basis"], dtype=float)
    scale = np.linalg.norm(basis, axis=1)

    if not np.allclose(basis[1, [0, 2]], 0, atol=1e-3) or not np.allclose(
        scale[0], scale[2]
    ):
        raise ValueError("Only upright circular cylinders are supported")

    radius = collider["radius"] * scale[0]
    half = collider["height"] * scale[1] / 2
    extent = np.array([radius, half, radius])

    return {
        "type": "cylinder",
        "center": center,
        "radius": radius,
        "bounds": (center - extent, center + extent),
    }


def cylinder_ray(origin, direction, mesh, epsilon):
    center = mesh["center"]
    low, high = mesh["bounds"]
    radius = mesh["radius"]
    offset = origin - center

    a = direction[0] ** 2 + direction[2] ** 2
    b = offset[0] * direction[0] + offset[2] * direction[2]
    c = offset[0] ** 2 + offset[2] ** 2 - radius**2

    hits = []
    disc = b * b - a * c

    if a > epsilon**2 and disc >= 0:
        for t in ((-b - math.sqrt(disc)) / a, (-b + math.sqrt(disc)) / a):
            point = origin + t * direction

            if epsilon < t <= 1 and low[1] <= point[1] <= high[1]:
                normal = point - center
                normal[1] = 0
                hits.append((t, normal / radius))

    if abs(direction[1]) > epsilon:
        for y, sign in ((low[1], -1), (high[1], 1)):
            t = (y - origin[1]) / direction[1]
            point = offset + t * direction

            if epsilon < t <= 1 and point[0] ** 2 + point[2] ** 2 <= radius**2:
                hits.append((t, np.array([0.0, sign, 0.0])))

    return min(hits, key=lambda hit: hit[0]) if hits else None


def prepare_collision_geometry(objects):
    collision_meshes = []

    for obj in objects:
        if not obj.get("solid", obj["type"] in ("block", "floor")):
            continue

        if obj.get("primitive_collision", False):
            exported = obj.get("colliders")
            if exported is None:
                raise ValueError(f"Missing exported colliders: {obj['id']}")

            for collider in exported:
                if collider.get("type") == "cylinder":
                    collision_meshes.append(prepare_cylinder(collider))
                    continue

                faces = [np.asarray(face, dtype=float) for face in collider["faces"]]

                if not faces:
                    raise ValueError(f"Empty exported collider: {obj['id']}")

                vertices = np.concatenate(faces)
                
                prepared = prepare_surfaces(
                    faces, prop=collider.get("type") in ("trimesh", "convex")
                )
                prepared["faces"] = faces
                prepared["type"] = collider.get("type", "convex")
                prepared["bounds"] = (vertices.min(axis=0), vertices.max(axis=0))

                collision_meshes.append(prepared)
        else:
            for mesh in obj["meshes"]:
                prepared = prepare_surfaces(mesh["vertices"][mesh["faces"]])
                prepared["bounds"] = mesh["bounds"]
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


def circle_polygon_support_points(center, radius, polygon, gradient, ceiling):
    points = []
    epsilon = PhysicsSettings.COLLISION_EPSILON

    if not polygon:
        return points

    closest = closest_polygon_point(center, polygon)
    if center.distance_squared_to(closest) <= (radius + epsilon) ** 2:
        points.append(closest)

    if point_in_polygon(center, polygon):
        points.append(center)

    if gradient.length_squared() > 0:
        direction = gradient.normalize() * (-1 if ceiling else 1)
        extreme = center + direction * radius

        if point_in_polygon(extreme, polygon):
            points.append(extreme)

    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        if center.distance_squared_to(a) <= radius * radius:
            points.append(a)

        edge = b - a
        length = edge.length_squared()

        if not length:
            continue

        offset = a - center
        linear = offset.dot(edge)
        discriminant = linear * linear - length * (
            offset.length_squared() - radius * radius
        )

        if discriminant < 0:
            continue

        root = math.sqrt(discriminant)

        for t in ((-linear - root) / length, (-linear + root) / length):
            if 0 <= t <= 1:
                points.append(a + edge * t)

    return points


def get_vertical_surface_height(
    position,
    radius,
    minimum_height,
    maximum_height,
    collision_meshes,
    ceiling=False,
    include_steep=False,
):
    result = None
    epsilon = PhysicsSettings.COLLISION_EPSILON
    group = "ceilings" if ceiling else ("support" if include_steep else "walkable")

    for mesh in collision_meshes:
        if not intersects_bounds(
            position,
            radius,
            mesh["bounds"],
            minimum_height - epsilon,
            maximum_height + epsilon,
        ):
            continue

        if mesh.get("type") == "cylinder":
            center = Vector2(mesh["center"][0], mesh["center"][2])
            height = mesh["bounds"][0 if ceiling else 1][1]
            if (
                position.distance_to(center) <= radius + mesh["radius"]
                and minimum_height - epsilon <= height <= maximum_height + epsilon
            ):
                if result is None or (height < result if ceiling else height > result):
                    result = height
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
            nx, ny, nz = surface["normal"]
            
            if abs(ny) <= epsilon:
                continue
            
            x, y, z = surface["vertices"][0]
            gradient = Vector2(-nx / ny, -nz / ny)
            points = circle_polygon_support_points(
                position, radius, polygon, gradient, ceiling
            )
            
            if not points:
                continue
            
            heights = [y + gradient.dot(point - Vector2(x, z)) for point in points]
            height = min(heights) if ceiling else max(heights)

            if not minimum_height - epsilon <= height <= maximum_height + epsilon:
                continue

            if result is None:
                result = height
            elif ceiling:
                result = min(result, height)
            else:
                result = max(result, height)

    return result


def get_geometry_support_height(
    position, radius, maximum_height, collision_meshes, include_steep=False
):
    return get_vertical_surface_height(
        position,
        radius,
        -math.inf,
        maximum_height,
        collision_meshes,
        include_steep=include_steep,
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

    if lower >= upper:
        return None

    strongest = None
    for mesh in collision_meshes:
        if not intersects_bounds(position, radius, mesh["bounds"], lower, upper):
            continue
        
        minimum, maximum = mesh["bounds"]
        
        if maximum[1] <= lower or minimum[1] >= upper:
            continue

        if mesh.get("type") == "cylinder":
            center = Vector2(mesh["center"][0], mesh["center"][2])
            correction = get_circle_collision_correction(
                position, radius, center, mesh["radius"]
            )
            
            if correction is not None and (
                strongest is None
                or correction.length_squared() > strongest.length_squared()
            ):
                strongest = correction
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
                if (
                    strongest is None
                    or correction.length_squared() > strongest.length_squared()
                ):
                    strongest = correction

    return strongest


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


def get_geometry_intersection(start, end, collision_meshes, first_hit=False):
    origin = np.asarray(start, dtype=float)
    direction = np.asarray(end, dtype=float) - origin
    segment_min = np.minimum(start, end)
    segment_max = np.maximum(start, end)
    epsilon = PhysicsSettings.COLLISION_EPSILON
    closest_t = math.inf
    closest_normal = None

    for mesh in collision_meshes:
        minimum, maximum = mesh["bounds"]

        if np.any(segment_max < minimum) or np.any(segment_min > maximum):
            continue

        if mesh.get("type") == "cylinder":
            hit = cylinder_ray(origin, direction, mesh, epsilon)
            if hit is not None:
                t, normal = hit
                if first_hit and t < 1.0 - epsilon:
                    return True

                if not first_hit and t < closest_t:
                    closest_t, closest_normal = t, normal
            continue

        for surface in mesh["surfaces"]:
            minimum, maximum = surface["bounds"]

            if np.any(segment_max < minimum) or np.any(segment_min > maximum):
                continue

            normal = surface["normal"]
            denominator = np.dot(normal, direction)

            if abs(denominator) < epsilon:
                continue

            t = np.dot(normal, surface["vertices"][0] - origin) / denominator

            if not epsilon < t <= 1.0 or t >= closest_t:
                continue

            point = origin + direction * t
            projected = Vector2(*np.delete(point, surface["axis"]))
            polygon = surface["ray_polygon"]

            if not point_in_polygon(projected, polygon):
                if (
                    projected.distance_squared_to(
                        closest_polygon_point(projected, polygon)
                    )
                    > epsilon**2
                ):
                    continue

            if first_hit:
                if t < 1.0 - epsilon:
                    return True
                continue

            closest_t = t
            closest_normal = normal

    if first_hit:
        return False

    if closest_normal is None:
        return None

    return tuple(origin + direction * closest_t), tuple(closest_normal)


def intersects_geometry(start, end, collision_meshes):
    return get_geometry_intersection(
        start,
        end,
        collision_meshes,
        first_hit=True,
    )

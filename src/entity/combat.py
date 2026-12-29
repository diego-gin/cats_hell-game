import math
import random

from pygame import Vector3

from settings import CombatSettings


def calculate_attack_fps(animation_fps, attack_rate):
    return animation_fps * attack_rate


def calculate_attack_interval(attack_rate):
    return 1.0 / attack_rate


def calculate_damage(attack_damage, attack_accuracy):
    if random.random() < attack_accuracy:
        return attack_damage

    return 0


def has_animation_impact(previous_time, current_time, fps, impact_frame):
    impact_time = impact_frame / fps

    return previous_time < impact_time <= current_time


def calculate_melee_distance(position, height, target_position, target_height):
    x, y, z = position
    target_x, target_y, target_z = target_position

    top = y + height
    target_top = target_y + target_height

    horizontal_distance = math.hypot(
        target_x - x,
        target_z - z,
    )

    vertical_distance = max(
        0.0,
        target_y - top,
        y - target_top,
    )

    return math.hypot(horizontal_distance, vertical_distance)


def calculate_ranged_distance(eye_position, target_eye_position):
    return math.dist(eye_position, target_eye_position)


def is_within_attack_angle(position, angle, target_position, attack_angle):
    offset = target_position - position

    if offset.length_squared() == 0:
        return True

    target_angle = math.atan2(-offset.x, -offset.y)

    difference = target_angle - angle
    difference = (difference + math.pi) % math.tau - math.pi

    half_angle = math.radians(attack_angle / 2)

    return abs(difference) <= half_angle


def is_headshot(target, impact_position):
    head_height = target.height * CombatSettings.HEADSHOT_HEIGHT_RATIO
    head_y = target.y + head_height

    return impact_position[1] >= head_y


def get_melee_targets(attacker, targets, attack_range, attack_angle, has_line_of_sight):
    valid_targets = []

    for target in targets:
        if not target.solid:
            continue

        distance = calculate_melee_distance(
            attacker.get_position(),
            attacker.height,
            target.get_position(),
            target.height,
        )

        if distance > attack_range:
            continue

        within_angle = is_within_attack_angle(
            attacker.position,
            attacker.angle,
            target.position,
            attack_angle,
        )

        if not within_angle:
            continue

        visible = has_line_of_sight(
            attacker.get_camera_position(),
            target.get_eye_position(),
        )

        if visible:
            valid_targets.append(target)

    return valid_targets


def get_closest_target(position, targets):
    if not targets:
        return None

    return min(
        targets,
        key=lambda target: position.distance_to(target.position),
    )


def calculate_shot_direction(angle, pitch, dispersion_angle=0.0):
    pitch = math.radians(pitch)

    horizontal = math.cos(pitch)

    direction = Vector3(
        -math.sin(angle) * horizontal,
        math.sin(pitch),
        -math.cos(angle) * horizontal,
    )

    if dispersion_angle <= 0.0:
        return tuple(direction)

    right = Vector3(
        math.cos(angle),
        0.0,
        -math.sin(angle),
    )

    up = right.cross(direction)

    max_offset = math.tan(math.radians(dispersion_angle))

    radius = math.sqrt(random.random()) * max_offset
    rotation = random.uniform(0.0, math.tau)

    offset_x = math.cos(rotation) * radius
    offset_y = math.sin(rotation) * radius

    direction += right * offset_x
    direction += up * offset_y

    direction = direction.normalize()

    return tuple(direction)


def get_shot_intersection(origin, direction, target):
    x, y, z = origin
    dx, dy, dz = direction

    target_x, target_y, target_z = target.get_position()
    target_top = target_y + target.height

    offset_x = x - target_x
    offset_z = z - target_z

    a = dx * dx + dz * dz
    b = 2.0 * (offset_x * dx + offset_z * dz)
    c = offset_x * offset_x + offset_z * offset_z
    c -= target.radius**2

    entry = 0.0
    exit = math.inf

    if a > 1e-12:
        discriminant = b * b - 4.0 * a * c

        if discriminant < 0.0:
            return None

        root = math.sqrt(discriminant)

        entry = max(0.0, (-b - root) / (2.0 * a))
        exit = (-b + root) / (2.0 * a)

    elif c > 0.0:
        return None

    if abs(dy) > 1e-12:
        bottom = (target_y - y) / dy
        top = (target_top - y) / dy

        entry = max(entry, min(bottom, top))
        exit = min(exit, max(bottom, top))

    elif not target_y <= y <= target_top:
        return None

    if entry > exit:
        return None

    return entry


def get_ranged_target(origin, direction, targets, attack_range, has_line_of_sight):
    closest_target = None
    closest_distance = attack_range

    x, y, z = origin
    dx, dy, dz = direction

    for target in targets:
        if not target.solid:
            continue

        distance = get_shot_intersection(origin, direction, target)

        if distance is None:
            continue

        if distance > closest_distance:
            continue

        impact_position = (
            x + dx * distance,
            y + dy * distance,
            z + dz * distance,
        )

        if not has_line_of_sight(origin, impact_position):
            continue

        closest_target = target
        closest_distance = distance

    if closest_target is None:
        return None

    impact_position = (
        x + dx * closest_distance,
        y + dy * closest_distance,
        z + dz * closest_distance,
    )

    return closest_target, impact_position


def get_melee_impact(attacker, target):
    origin = Vector3(attacker.get_camera_position())

    center = Vector3(target.get_position())

    offset = center - origin

    # Horizontal direction on the enemy
    angle = math.atan2(-offset.x, -offset.z)

    direction = calculate_shot_direction(
        angle,
        attacker.pitch,
    )

    distance = get_shot_intersection(
        origin,
        direction,
        target,
    )

    if distance is not None:
        position = origin + Vector3(direction) * distance

        return tuple(position)

    # Maintain the splatter on the enemy body area
    horizontal = Vector3(offset.x, 0.0, offset.z)

    if horizontal.length_squared() > 0:
        horizontal = horizontal.normalize()

    position = center - horizontal * target.radius

    horizontal_distance = math.hypot(
        position.x - origin.x,
        position.z - origin.z,
    )

    pitch = math.radians(attacker.pitch)

    impact_y = origin.y + horizontal_distance * math.tan(pitch)

    minimum_y = target.y + target.height * 0.05
    maximum_y = target.y + target.height * 0.95

    position.y = max(minimum_y, min(impact_y, maximum_y))

    return tuple(position)

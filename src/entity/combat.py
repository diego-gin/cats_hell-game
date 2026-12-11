
import math
import random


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

    top = z + height
    target_top = target_z + target_height

    horizontal_distance = math.hypot(target_x - x, target_y - y,)

    vertical_distance = max(
        0.0,
        target_z - top,
        z - target_top,
    )

    return math.hypot(horizontal_distance, vertical_distance,)


def calculate_ranged_distance(eye_position, target_eye_position):
    return math.dist(eye_position, target_eye_position)


def is_within_attack_angle(position, angle, target_position, attack_angle):
    offset = target_position - position

    if offset.length_squared() == 0:
        return True

    target_angle = math.atan2(offset.y, offset.x)

    difference = target_angle - angle
    difference = (difference + math.pi) % math.tau - math.pi

    half_angle = math.radians(attack_angle / 2)

    return abs(difference) <= half_angle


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


def calculate_shot_direction(angle, pitch):
    pitch = math.radians(pitch)

    x = math.cos(angle) * math.cos(pitch)
    y = math.sin(angle) * math.cos(pitch)
    z = math.sin(pitch)

    return x, y, z


def get_shot_intersection(origin, direction, target):
    x, y, z = origin
    dx, dy, dz = direction

    target_x, target_y, target_z = target.get_position()
    target_top = target_z + target.height

    offset_x = x - target_x
    offset_y = y - target_y

    a = dx * dx + dy * dy
    b = 2.0 * (offset_x * dx + offset_y * dy)
    c = offset_x * offset_x + offset_y * offset_y
    c -= target.radius ** 2

    discriminant = b * b - 4.0 * a * c

    if discriminant < 0.0:
        return None

    root = math.sqrt(discriminant)

    entry = (-b - root) / (2.0 * a)
    exit = (-b + root) / (2.0 * a)

    if abs(dz) > 0.0001:
        bottom = (target_z - z) / dz
        top = (target_top - z) / dz

        entry = max(entry, min(bottom, top))
        exit = min(exit, max(bottom, top))

    elif not target_z <= z <= target_top:
        return None

    entry = max(0.0, entry)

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

    return closest_target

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
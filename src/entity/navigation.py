
import pygame

from settings import EnemySettings
from .movement import get_step_height


def can_advance(entity, direction, check_collision, get_support_height):
    distance = EnemySettings.NAVIGATION_DISTANCE
    position = entity.position + direction * distance

    correction = check_collision(
        entity, position, entity.radius, entity.z
    )

    if correction is None:
        return True

    step_height = get_step_height(
        entity,
        position,
        check_collision,
        get_support_height,
    )

    return step_height is not None


def get_navigation_direction(
    entity, direction, check_collision, get_support_height
):
    if can_advance(
        entity, direction, check_collision, get_support_height
    ):
        return direction

    for angle in EnemySettings.NAVIGATION_ANGLES:
        alternative = direction.rotate(angle)

        if can_advance(
            entity,
            alternative,
            check_collision,
            get_support_height,
        ):
            return alternative

    return pygame.Vector2()
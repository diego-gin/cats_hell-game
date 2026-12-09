
from settings import PhysicsSettings


def get_step_height(entity, position, check_collision, get_support_height):
    if not entity.grounded:
        return None

    maximum_height = entity.z + PhysicsSettings.STEP_HEIGHT
    maximum_height += PhysicsSettings.COLLISION_EPSILON

    support_height = get_support_height(
        position, entity.radius, maximum_height
    )

    if support_height <= entity.z:
        return None

    correction = check_collision(
        entity, position, entity.radius, support_height
    )

    if correction is not None:
        return None

    return support_height


def try_step(entity, position, check_collision, get_support_height):
    support_height = get_step_height(
        entity,
        position,
        check_collision,
        get_support_height,
    )

    if support_height is None:
        return False

    entity.position = position
    entity.z = support_height

    return True


def move_horizontal(entity, displacement, check_collision, get_support_height):
    next_position = entity.position + displacement

    for _ in range(PhysicsSettings.COLLISION_ITERATIONS):
        correction = check_collision(
            entity, next_position, entity.radius, entity.z
        )

        if correction is None:
            entity.position = next_position
            return

        if try_step(
            entity,
            next_position,
            check_collision,
            get_support_height,
        ):
            return

        next_position += correction

    if check_collision(
        entity, next_position, entity.radius, entity.z
    ) is None:
        entity.position = next_position


def move_vertical(entity, dt, get_support_height):
    support_height = get_support_height(
        entity.position, entity.radius, entity.z
    )

    entity.support_height = support_height

    entity.vertical_velocity -= PhysicsSettings.GRAVITY * dt

    next_z = entity.z + entity.vertical_velocity * dt

    if entity.vertical_velocity <= 0 and next_z <= support_height:
        entity.z = support_height
        entity.vertical_velocity = 0.0
        entity.grounded = True

    else:
        entity.z = next_z
        entity.grounded = False
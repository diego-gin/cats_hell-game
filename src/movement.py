from settings import PhysicsSettings


def get_step_height(entity, position, check_collision, get_support_height,):
    if not entity.grounded:
        return None

    maximum_height = entity.y + PhysicsSettings.STEP_HEIGHT

    support_height = get_support_height(
        position,
        entity.radius,
        maximum_height,
    )

    if support_height is None:
        return None

    height_difference = support_height - entity.y
    epsilon = PhysicsSettings.COLLISION_EPSILON

    if height_difference <= epsilon:
        return None

    correction = check_collision(
        entity,
        position,
        entity.radius,
        support_height,
    )

    if correction is not None:
        return None

    return support_height


def move_horizontal(
    entity,
    displacement,
    check_collision,
    get_support_height,
):
    next_position = entity.position + displacement

    for _ in range(PhysicsSettings.COLLISION_ITERATIONS):
        step_height = get_step_height(
            entity,
            next_position,
            check_collision,
            get_support_height,
        )

        if step_height is not None:
            entity.position = next_position
            entity.y = step_height
            return

        correction = check_collision(
            entity,
            next_position,
            entity.radius,
            entity.y,
        )

        if correction is None:
            entity.position = next_position
            return

        next_position += correction

    correction = check_collision(
        entity,
        next_position,
        entity.radius,
        entity.y,
    )

    if correction is None:
        entity.position = next_position


def move_vertical(
    entity,
    dt,
    get_support_height,
    get_ceiling_height,
):
    entity.vertical_velocity -= PhysicsSettings.GRAVITY * dt

    next_y = entity.y + entity.vertical_velocity * dt

    support_height = get_support_height(
        entity.position,
        entity.radius,
        entity.y,
    )

    entity.support_height = support_height

    if entity.grounded and entity.vertical_velocity <= 0:
        if support_height is not None:
            height_difference = entity.y - support_height

            if 0 <= height_difference <= PhysicsSettings.STEP_HEIGHT:
                entity.y = support_height
                entity.vertical_velocity = 0.0
                return

    if entity.vertical_velocity <= 0:
        if support_height is not None and next_y <= support_height:
            entity.y = support_height
            entity.vertical_velocity = 0.0
            entity.grounded = True
            return

    else:
        current_top = entity.y + entity.height
        next_top = next_y + entity.height

        ceiling_height = get_ceiling_height(
            entity.position,
            entity.radius,
            current_top,
            next_top,
        )

        if ceiling_height is not None:
            entity.y = ceiling_height - entity.height
            entity.vertical_velocity = 0.0
            entity.grounded = False
            return

    entity.y = next_y
    entity.grounded = False

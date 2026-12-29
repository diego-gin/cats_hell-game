import math

from settings import PhysicsSettings


def get_step_height(
    entity,
    position,
    check_collision,
    get_support_height,
):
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

    snap_distance = min(
        PhysicsSettings.GROUND_SNAP_DISTANCE,
        PhysicsSettings.STEP_HEIGHT,
    )

    if not -snap_distance <= height_difference <= PhysicsSettings.STEP_HEIGHT:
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


def recover_contact(entity, position, check_collision):
    # Resolve existing penetration locally, without crossing a solid obstacle.
    epsilon = PhysicsSettings.COLLISION_EPSILON
    limit = entity.radius * 0.25
    candidate = position.copy()
    travelled = 0.0

    for _ in range(PhysicsSettings.COLLISION_ITERATIONS):
        correction = check_collision(entity, candidate, entity.radius, entity.y)
        if correction is None:
            return candidate

        distance = correction.length()
        if distance <= epsilon or travelled + distance > limit:
            return None

        candidate += correction
        travelled += distance

    if check_collision(entity, candidate, entity.radius, entity.y) is None:
        return candidate
    return None


def advance_to_contact(entity, displacement, check_collision):
    origin = entity.position.copy()
    target = origin + displacement
    correction = check_collision(entity, target, entity.radius, entity.y)

    if correction is None:
        entity.position = target
        return None, 0.0

    if check_collision(entity, origin, entity.radius, entity.y) is not None:
        recovered = recover_contact(entity, origin, check_collision)
        if recovered is None:
            return correction, 1.0

        entity.position = recovered
        origin = recovered
        target = origin + displacement
        correction = check_collision(entity, target, entity.radius, entity.y)

        if correction is None:
            entity.position = target
            return None, 0.0

    low, high = 0.0, 1.0

    for _ in range(8):
        middle = (low + high) * 0.5
        candidate = origin + displacement * middle
        contact = check_collision(entity, candidate, entity.radius, entity.y)

        if contact is None:
            low = middle
        else:
            high = middle
            correction = contact

    entity.position = origin + displacement * low

    return correction, 1.0 - low


def move_horizontal(entity, displacement, check_collision, get_support_height):
    epsilon = PhysicsSettings.COLLISION_EPSILON

    distance = displacement.length()

    if distance <= epsilon:
        return

    steps = max(1, math.ceil(distance / max(entity.radius * 0.5, epsilon)))
    increment = displacement / steps

    for _ in range(steps):
        origin = entity.position.copy()
        target = origin + increment
        step = get_step_height(entity, target, check_collision, get_support_height)

        if step is not None:
            entity.position = target
            entity.y = step
            continue

        correction, fraction = advance_to_contact(entity, increment, check_collision)

        if correction is None:
            step = get_step_height(
                entity, entity.position, check_collision, get_support_height
            )
            if step is not None:
                entity.y = step
            continue

        if correction.length_squared() <= epsilon**2:
            break

        normal = correction.normalize()
        remaining = increment * fraction
        inward = remaining.dot(normal)

        if inward < 0:
            remaining -= normal * inward

        if remaining.dot(increment) > epsilon**2:
            advance_to_contact(entity, remaining, check_collision)

        step = get_step_height(
            entity, entity.position, check_collision, get_support_height
        )

        if step is not None:
            entity.y = step

        if entity.position.distance_squared_to(origin) <= epsilon**2:
            break


def move_vertical(
    entity,
    dt,
    get_support_height,
    get_ceiling_height,
):
    if entity.grounded and entity.vertical_velocity <= 0:
        support_height = get_support_height(
            entity.position,
            entity.radius,
            entity.y,
            include_steep=True,
        )

        if support_height is not None:
            difference = entity.y - support_height
            snap_distance = min(
                PhysicsSettings.GROUND_SNAP_DISTANCE,
                PhysicsSettings.STEP_HEIGHT,
            )

            if -PhysicsSettings.COLLISION_EPSILON <= difference <= snap_distance:
                entity.y = support_height
                entity.support_height = support_height
                entity.vertical_velocity = 0.0
                return

    entity.vertical_velocity -= PhysicsSettings.GRAVITY * dt

    next_y = entity.y + entity.vertical_velocity * dt

    support_height = get_support_height(
        entity.position,
        entity.radius,
        entity.y,
        include_steep=True,
    )

    entity.support_height = support_height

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


import math, pygame

from settings import PlayerSettings


class Player:
    def __init__(self):
        self.position = pygame.Vector2(2.5, 4.5)
        self.z = 0
        self.vertical_velocity = 0.0
        self.grounded = True

        self.camera_height = PlayerSettings.CAMERA_HEIGHT
        self.crouching = False

        self.stamina = 1.0
        self.sprinting = False
        self.sprint_decay = 0.0
        self.sprint_requested = False

        self.angle = 0.0
        self.pitch = 0.0


    def get_camera_position(self):
        x, y = self.position

        camera_z = self.z + self.camera_height

        return x, y, camera_z        


    def rotate(self, mouse_dx, mouse_dy):
        self.angle += mouse_dx * PlayerSettings.MOUSE_SENSITIVITY
        self.angle %= math.tau

        self.pitch -= mouse_dy * PlayerSettings.MOUSE_SENSITIVITY_Y

        self.pitch = max(
            -PlayerSettings.MAX_PITCH,
            min(self.pitch, PlayerSettings.MAX_PITCH),
        )


    def try_step(self, position, check_collision, get_support_height):
        if not self.grounded:
            return False

        maximum_height = self.z + PlayerSettings.STEP_HEIGHT
        maximum_height += PlayerSettings.COLLISION_EPSILON

        support_height = get_support_height(
            position, PlayerSettings.RADIUS, maximum_height
        )

        if support_height <= self.z:
            return False

        correction = check_collision(
            position, PlayerSettings.RADIUS, support_height
        )

        if correction is not None:
            return False

        self.position = position
        self.z = support_height

        return True


    def move_horizontal(self, displacement, check_collision, get_support_height):
        next_position = self.position + displacement

        for _ in range(PlayerSettings.COLLISION_ITERATIONS):
            correction = check_collision(
                next_position, PlayerSettings.RADIUS, self.z
            )

            if correction is None:
                self.position = next_position
                return

            if self.try_step(
                next_position, check_collision, get_support_height
            ):
                return

            next_position += correction

        if check_collision(
            next_position, PlayerSettings.RADIUS, self.z
        ) is None:
            self.position = next_position


    def move_vertical(self, dt, get_support_height):
        support_height = get_support_height(
            self.position, PlayerSettings.RADIUS, self.z
        )

        self.vertical_velocity -= PlayerSettings.GRAVITY * dt

        next_z = self.z + self.vertical_velocity * dt

        if self.vertical_velocity <= 0 and next_z <= support_height:
            self.z = support_height
            self.vertical_velocity = 0.0
            self.grounded = True

        else:
            self.z = next_z
            self.grounded = False


    def update_sprint(self, dt, keys, moving):
        shift_pressed = keys[pygame.K_LSHIFT]

        requested = shift_pressed and not self.sprint_requested
        self.sprint_requested = shift_pressed

        can_sprint = moving and not self.crouching

        if requested and can_sprint and self.stamina >= 1.0:
            self.sprinting = True

        if self.sprinting:
            if can_sprint and shift_pressed:
                consumption = dt / PlayerSettings.SPRINT_DURATION
                self.stamina = max(0.0, self.stamina - consumption)

            if not can_sprint or not shift_pressed or self.stamina <= 0:
                self.sprinting = False
                self.sprint_decay = PlayerSettings.SPRINT_DECAY_DURATION

        elif self.sprint_decay > 0:
            self.sprint_decay = max(0.0, self.sprint_decay - dt)

        else:
            recovery = dt / PlayerSettings.STAMINA_RECOVERY_TIME
            self.stamina = min(1.0, self.stamina + recovery)


    def get_movement_speed(self):
        if self.crouching:
            return PlayerSettings.CROUCH_SPEED

        if self.sprinting:
            return PlayerSettings.SPRINT_SPEED

        if self.sprint_decay > 0:
            progress = 1.0 - self.sprint_decay / PlayerSettings.SPRINT_DECAY_DURATION

            decay = (10.0 ** progress - 1.0) / 9.0

            speed_difference = PlayerSettings.SPRINT_SPEED - PlayerSettings.SPEED
            remaining_speed = speed_difference * (1.0 - decay)

            return PlayerSettings.SPEED + remaining_speed

        return PlayerSettings.SPEED            


    def update_crouch(self, dt, keys, get_support_height):
        self.crouching = keys[pygame.K_LCTRL]

        target_height = PlayerSettings.CAMERA_HEIGHT

        if self.crouching:
            target_height = PlayerSettings.CROUCH_HEIGHT

        previous_height = self.camera_height
        transition = PlayerSettings.CROUCH_TRANSITION_SPEED * dt

        if self.camera_height > target_height:
            self.camera_height = max(
                target_height,
                self.camera_height - transition
            )

        elif self.camera_height < target_height:
            self.camera_height = min(
                target_height,
                self.camera_height + transition
            )

        if not self.grounded:
            height_difference = previous_height - self.camera_height

            if height_difference == 0:
                return

            next_z = self.z + height_difference

            if height_difference < 0:
                support_height = get_support_height(
                    self.position, PlayerSettings.RADIUS, self.z
                )

                next_z = max(next_z, support_height)

            self.z = next_z


    def jump(self):
        if not self.grounded:
            return

        self.vertical_velocity = PlayerSettings.JUMP_SPEED
        self.grounded = False


    def update(self, dt, keys, check_collision, get_support_height):
        self.update_crouch(dt, keys, get_support_height)

        forward = pygame.Vector2(
            math.cos(self.angle),
            math.sin(self.angle)
        )

        right = pygame.Vector2(-forward.y, forward.x)

        direction = pygame.Vector2()

        if keys[pygame.K_w]:
            direction += forward

        if keys[pygame.K_s]:
            direction -= forward

        if keys[pygame.K_d]:
            direction += right

        if keys[pygame.K_a]:
            direction -= right

        moving = direction.length_squared() > 0

        self.update_sprint(dt, keys, moving)

        if moving:
            direction = direction.normalize()

            speed = self.get_movement_speed()
            displacement = direction * speed * dt

            self.move_horizontal(
                displacement,
                check_collision,
                get_support_height,
            )

        self.move_vertical(dt, get_support_height)
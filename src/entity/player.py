import math
import random

import pygame

from movement import move_horizontal, move_vertical
from settings import PlayerSettings, ADSSettings

from .animation import Animation
from .weapons import Weapons


class Player:
    def __init__(self, position, angle):
        x, y, z = position

        self.position = pygame.Vector2(x, z)
        self.y = y
        self.support_height = None
        self.vertical_velocity = 0.0

        self.grounded = False

        self.radius = PlayerSettings.RADIUS
        self.height = PlayerSettings.HEIGHT

        self.solid = True

        self.camera_height = PlayerSettings.CAMERA_HEIGHT
        self.step_camera_offset = 0.0

        self.crouching = False

        self.health = PlayerSettings.MAX_HEALTH
        self.armor = 0

        self.damage_directions = []

        self.hit_sound_count = 0
        self.hit_sound_interval = random.randint(*PlayerSettings.HIT_SOUND_INTERVAL)

        self.dead = False

        self.sound_events = []

        self.idle_sound_timer = random.uniform(*PlayerSettings.IDLE_SOUND_INTERVAL)

        self.step_distance = 0.0

        self.weapons = Weapons()

        self.name = "cat"

        self.resources = None

        self.offset_z = 0.0

        self.animation = None
        self.animation_name = None
        self.animation_state = None

        self.stamina = PlayerSettings.MAX_STAMINA

        self.sprinting = False
        self.sprint_decay = 0.0
        self.sprint_requested = False

        self.angle = angle
        self.pitch = 0.0

        self.aiming = False
        self.aim_progress = 0.0

    def set_resources(self, resources):
        self.resources = resources
        self.offset_z = resources["offset_z"]

    def start_animation(self, name):
        self.animation_state = name
        self.animation_name = name

        resource = self.resources["animations"][name]

        self.animation = Animation(
            resource["data"],
            resource["settings"],
        )

    def get_position(self):
        x, z = self.position

        return x, self.y, z

    def get_camera_position(self):
        x, z = self.position

        camera_y = self.y + self.camera_height + self.step_camera_offset

        return x, camera_y, z

    def update_step_camera(self, dt, previous_y, was_grounded):
        if self.grounded and was_grounded:
            difference = self.y - previous_y
            self.step_camera_offset -= difference

        smoothing = PlayerSettings.STEP_CAMERA_SMOOTHING
        self.step_camera_offset *= math.exp(-smoothing * dt)

        if abs(self.step_camera_offset) < 0.0001:
            self.step_camera_offset = 0.0

    def update_aim(self, dt, aim_pressed, weapon_ready):
        settings = self.weapons.get_equipped_settings()

        self.aiming = (
            aim_pressed
            and weapon_ready
            and settings["attack_type"] == "ranged"
            and not self.weapons.reloading
            and not self.sprinting
            and not self.dead
        )

        step = dt / ADSSettings.TRANSITION_DURATION

        if self.aiming:
            self.aim_progress = min(1.0, self.aim_progress + step)
        else:
            self.aim_progress = max(0.0, self.aim_progress - step)

    def rotate(self, mouse_dx, mouse_dy):
        if self.dead:
            return

        sensitivity = (
            1.0 - (1.0 - ADSSettings.SENSITIVITY_MULTIPLIER) * self.aim_progress
        )

        self.angle -= mouse_dx * PlayerSettings.MOUSE_SENSITIVITY * sensitivity
        self.angle %= math.tau

        self.pitch -= mouse_dy * PlayerSettings.MOUSE_SENSITIVITY_Y * sensitivity
        self.pitch = max(
            -PlayerSettings.MAX_PITCH,
            min(self.pitch, PlayerSettings.MAX_PITCH),
        )

    def update_sprint(self, dt, keys, moving):
        shift_pressed = keys[pygame.K_LSHIFT]

        requested = shift_pressed and not self.sprint_requested

        self.sprint_requested = shift_pressed

        can_sprint = moving and not self.crouching

        if not shift_pressed or not can_sprint:
            self.sprinting = False
            self.sprint_decay = 0.0

        if requested and can_sprint and self.stamina >= PlayerSettings.MAX_STAMINA:
            self.sprinting = True

        sprint_duration = PlayerSettings.SPRINT_DURATION
        decay_duration = PlayerSettings.SPRINT_DECAY_DURATION

        total_duration = sprint_duration + decay_duration

        consumption = PlayerSettings.MAX_STAMINA * dt / total_duration

        decay_stamina = PlayerSettings.MAX_STAMINA * decay_duration / total_duration

        if self.sprinting:
            self.stamina = max(decay_stamina, self.stamina - consumption)

            if self.stamina <= decay_stamina:
                self.sprinting = False
                self.sprint_decay = decay_duration

        elif self.sprint_decay > 0:
            self.sprint_decay = max(0.0, self.sprint_decay - dt)

            self.stamina = max(0.0, self.stamina - consumption)

            if self.sprint_decay == 0:
                self.stamina = 0.0

        else:
            recovery = (
                PlayerSettings.MAX_STAMINA * dt / PlayerSettings.STAMINA_RECOVERY_TIME
            )

            self.stamina = min(PlayerSettings.MAX_STAMINA, self.stamina + recovery)

    def get_movement_speed(self):
        if self.crouching:
            return PlayerSettings.CROUCH_SPEED

        if self.sprinting:
            return PlayerSettings.SPRINT_SPEED

        if self.sprint_decay > 0:
            progress = 1.0 - self.sprint_decay / PlayerSettings.SPRINT_DECAY_DURATION

            decay = (10.0**progress - 1.0) / 9.0

            speed_difference = PlayerSettings.SPRINT_SPEED - PlayerSettings.SPEED

            remaining_speed = speed_difference * (1.0 - decay)

            return PlayerSettings.SPEED + remaining_speed

        return PlayerSettings.SPEED

    def update_crouch(
        self,
        dt,
        keys,
        get_support_height,
        has_vertical_clearance,
    ):
        self.crouching = keys[pygame.K_LCTRL]

        target_height = PlayerSettings.CAMERA_HEIGHT

        if self.crouching:
            target_height = PlayerSettings.CROUCH_HEIGHT

        transition = PlayerSettings.CROUCH_TRANSITION_SPEED * dt

        next_camera_height = self.camera_height

        if self.camera_height > target_height:
            next_camera_height = max(
                target_height,
                self.camera_height - transition,
            )

        elif self.camera_height < target_height:
            next_camera_height = min(
                target_height,
                self.camera_height + transition,
            )

        height_difference = next_camera_height - self.camera_height

        next_height = self.height + height_difference
        next_y = self.y

        if not self.grounded:
            next_y -= height_difference

            if height_difference > 0:
                support_height = get_support_height(
                    self.position,
                    self.radius,
                    self.y,
                )

                if support_height is not None:
                    next_y = max(next_y, support_height)

        if height_difference > 0:
            clearance = has_vertical_clearance(
                self.position,
                self.radius,
                next_y,
                self.height,
                next_height,
            )

            if not clearance:
                self.crouching = True
                return

        self.camera_height = next_camera_height
        self.height = next_height
        self.y = next_y

    def jump(self):
        if self.dead:
            return

        if not self.grounded:
            return

        self.vertical_velocity = PlayerSettings.JUMP_SPEED

        self.grounded = False

        self.sound_events.append("jump")

    def get_damage_directions(self, source_position):
        direction = source_position - self.position

        forward = pygame.Vector2(
            -math.sin(self.angle),
            -math.cos(self.angle),
        )

        right = pygame.Vector2(-forward.y, forward.x)

        frontal = direction.dot(forward)
        lateral = direction.dot(right)

        threshold = math.tan(math.radians(22.5))
        directions = []

        if abs(frontal) >= abs(lateral) * threshold:
            directions.append("top" if frontal >= 0 else "bottom")

        if abs(lateral) >= abs(frontal) * threshold:
            directions.append("right" if lateral >= 0 else "left")

        return directions

    def take_damage(self, damage, source_position=None):
        if self.dead or damage <= 0:
            return

        absorbed_damage = min(self.armor, damage)

        self.armor -= absorbed_damage

        remaining_damage = damage - absorbed_damage

        self.health = max(0, self.health - remaining_damage)

        if source_position is not None:
            directions = self.get_damage_directions(source_position)
            self.damage_directions.extend(directions)

        if self.health == 0:
            self.dead = True
            self.sprinting = False
            self.sprint_decay = 0.0
            self.weapons.cancel_actions()
            self.start_animation("death")
            self.sound_events.append("death")

        else:
            self.hit_sound_count += 1

            if self.hit_sound_count >= self.hit_sound_interval:
                self.sound_events.append("hit")

                self.hit_sound_count = 0
                self.hit_sound_interval = random.randint(
                    *PlayerSettings.HIT_SOUND_INTERVAL
                )

    def heal(self, amount):
        if self.dead or amount <= 0:
            return False

        if self.health >= PlayerSettings.MAX_HEALTH:
            return False

        self.health = min(self.health + amount, PlayerSettings.MAX_HEALTH)

        return True

    def restore_armor(self, amount):
        if self.dead or amount <= 0:
            return False

        if self.armor >= PlayerSettings.MAX_ARMOR:
            return False

        self.armor = min(self.armor + amount, PlayerSettings.MAX_ARMOR)

        return True

    def update_idle_sound(self, dt):
        self.idle_sound_timer -= dt

        if self.idle_sound_timer > 0.0:
            return

        self.sound_events.append("idle")

        self.idle_sound_timer = random.uniform(*PlayerSettings.IDLE_SOUND_INTERVAL)

    def get_step_distance(self):
        speed = self.get_movement_speed()

        speed_difference = PlayerSettings.SPRINT_SPEED - PlayerSettings.SPEED

        progress = (speed - PlayerSettings.SPEED) / speed_difference
        progress = max(0.0, min(1.0, progress))

        distance_difference = (
            PlayerSettings.SPRINT_STEP_DISTANCE - PlayerSettings.STEP_DISTANCE
        )

        return PlayerSettings.STEP_DISTANCE + distance_difference * progress

    def update_footsteps(self, previous_position, was_grounded):
        if not self.grounded or not was_grounded:
            self.step_distance = 0.0
            return

        distance = self.position.distance_to(previous_position)
        step_length = self.get_step_distance()

        self.step_distance += distance / step_length

        if self.step_distance >= 1.0:
            self.step_distance -= 1.0

            if not self.crouching:
                self.sound_events.append("walk")

    def update_cinematic(
        self,
        dt,
        get_support_height,
        get_ceiling_height,
    ):
        move_vertical(
            self,
            dt,
            get_support_height,
            get_ceiling_height,
        )

        self.animation.update(dt)

    def update(
        self,
        dt,
        keys,
        check_collision,
        get_support_height,
        get_ceiling_height,
        has_vertical_clearance,
    ):
        if self.dead:
            self.update_cinematic(
                dt,
                get_support_height,
                get_ceiling_height,
            )

            return

        previous_position = self.position.copy()
        was_grounded = self.grounded

        self.update_crouch(
            dt,
            keys,
            get_support_height,
            has_vertical_clearance,
        )

        previous_y = self.y

        forward = pygame.Vector2(
            -math.sin(self.angle),
            -math.cos(self.angle),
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

            move_horizontal(
                self,
                displacement,
                check_collision,
                get_support_height,
            )

        move_vertical(self, dt, get_support_height, get_ceiling_height)

        self.update_step_camera(dt, previous_y, was_grounded)

        if self.grounded and not was_grounded:
            self.sound_events.append("land")

        self.update_footsteps(previous_position, was_grounded)

        self.update_idle_sound(dt)

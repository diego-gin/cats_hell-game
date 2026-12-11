
import math
import pygame

from settings import PlayerSettings
from effects.blood_pool import BloodPool

from .animation import Animation
from .movement import move_horizontal, move_vertical
from .weapons import Weapons


class Player:
    def __init__(self):
        self.position = pygame.Vector2(2.5, 4.5)
        self.z = 0
        self.support_height = 0.0
        self.vertical_velocity = 0.0
        
        self.grounded = True

        self.radius = PlayerSettings.RADIUS
        self.height = PlayerSettings.HEIGHT

        self.solid = True
        
        self.camera_height = PlayerSettings.CAMERA_HEIGHT

        self.crouching = False

        self.health = PlayerSettings.MAX_HEALTH
        self.dead = False

        self.sound_events = []

        self.step_distance = 0.0

        self.weapons = Weapons()

        self.name = "cat"

        self.resources = None

        self.offset_z = 0.0

        self.animation = None
        self.animation_name = None
        self.animation_state = None

        self.blood_pool = BloodPool()

        self.stamina = PlayerSettings.MAX_STAMINA

        self.sprinting = False
        self.sprint_decay = 0.0
        self.sprint_requested = False

        self.angle = 0.0
        self.pitch = 0.0


    def set_resources(self, resources):
        self.resources = resources
        self.offset_z = resources["offset_z"]


    def start_death_animation(self):
        self.animation_state = "death"
        self.animation_name = "death"

        resource = self.resources["animations"]["death"]

        self.blood_pool.configure(resource["settings"])

        self.animation = Animation(resource["data"], resource["settings"],)    


    def get_position(self):
        x, y = self.position

        return x, y, self.z


    def get_camera_position(self):
        x, y = self.position

        camera_z = self.z + self.camera_height

        return x, y, camera_z


    def rotate(self, mouse_dx, mouse_dy):
        if self.dead:
            return

        self.angle += mouse_dx * PlayerSettings.MOUSE_SENSITIVITY
        self.angle %= math.tau

        self.pitch -= mouse_dy * PlayerSettings.MOUSE_SENSITIVITY_Y
        self.pitch = max(-PlayerSettings.MAX_PITCH, min(self.pitch, PlayerSettings.MAX_PITCH),)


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

        if self.sprinting:
            consumption = PlayerSettings.MAX_STAMINA * dt / PlayerSettings.SPRINT_DURATION

            self.stamina = max(0.0, self.stamina - consumption)

            if self.stamina <= 0:
                self.sprinting = False
                self.sprint_decay = PlayerSettings.SPRINT_DECAY_DURATION

        elif self.sprint_decay > 0:
            self.sprint_decay = max(0.0, self.sprint_decay - dt)

        else:
            recovery = PlayerSettings.MAX_STAMINA * dt / PlayerSettings.STAMINA_RECOVERY_TIME

            self.stamina = min(PlayerSettings.MAX_STAMINA, self.stamina + recovery)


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
            self.camera_height = max(target_height, self.camera_height - transition)

        elif self.camera_height < target_height:
            self.camera_height = min(target_height, self.camera_height + transition)

        height_difference = PlayerSettings.CAMERA_HEIGHT - self.camera_height

        self.height = PlayerSettings.HEIGHT - height_difference

        if not self.grounded:
            height_difference = previous_height - self.camera_height

            if height_difference == 0:
                return

            next_z = self.z + height_difference

            if height_difference < 0:
                support_height = get_support_height(self.position, self.radius, self.z)

                next_z = max(next_z, support_height)

            self.z = next_z


    def jump(self):
        if self.dead:
            return

        if not self.grounded:
            return

        self.vertical_velocity = PlayerSettings.JUMP_SPEED

        self.grounded = False

        self.sound_events.append("jump")


    def take_damage(self, damage):
        if self.dead or damage <= 0:
            return

        self.health = max(0, self.health - damage)

        if self.health == 0:
            self.dead = True
            self.sprinting = False
            self.sprint_decay = 0.0
            self.weapons.cancel_actions()
            self.start_death_animation()
            self.sound_events.append("death")

        else:
            self.sound_events.append("hurt")


    def heal(self, amount):
        if self.dead:
            return

        self.health += amount
        self.health = min(self.health, PlayerSettings.MAX_HEALTH)


    def update_footsteps(self, previous_position, was_grounded):
        if not self.grounded or not was_grounded:
            self.step_distance = 0.0
            return

        distance = self.position.distance_to(previous_position)

        self.step_distance += distance

        if self.step_distance >= PlayerSettings.STEP_DISTANCE:
            self.step_distance -= PlayerSettings.STEP_DISTANCE

            effect_name = "walk"

            if self.crouching:
                effect_name = "crouch"

            self.sound_events.append(effect_name)


    def update(self, dt, keys, check_collision, get_support_height):
        if self.dead:
            move_vertical(self, dt, get_support_height)

            self.animation.update(dt)
            self.blood_pool.update(
                dt,
                (*self.position, self.support_height),
                self.angle,
                self.animation.finished,
                self.grounded,
            )

            return

        previous_position = self.position.copy()

        was_grounded = self.grounded
        
        self.update_crouch(dt, keys, get_support_height)

        forward = pygame.Vector2(math.cos(self.angle), math.sin(self.angle))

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

        move_vertical(self, dt, get_support_height)

        if self.grounded and not was_grounded:
            self.sound_events.append("land")

        self.update_footsteps(previous_position, was_grounded)
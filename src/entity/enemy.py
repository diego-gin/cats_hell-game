import math
import random

import pygame

import settings as cfg

from movement import move_horizontal, move_vertical

from . import combat
from .animation import Animation
from .behaviour import Behaviour
from .navigation import get_navigation_direction


class Enemy:
    def __init__(self, name, position, resources, angle):
        self.name = name
        x, y, z = position

        self.position = pygame.Vector2(x, z)
        self.y = y
        self.support_height = None
        self.vertical_velocity = 0.0

        self.grounded = False

        self.radius = resources["radius"]
        self.height = resources["height"]

        self.solid = True

        self.max_health = resources["health"]
        self.health = self.max_health

        self.is_boss = name == "gman"

        self.dead = False

        self.speed = resources["speed"]
        self.attack_type = resources["attack_type"]
        self.attack_damage = resources["attack_damage"]
        self.attack_accuracy = resources["attack_accuracy"]
        self.attack_rate = resources["attack_rate"]

        self.attack_timer = 0.0

        self.muzzle_flash_started = None
        self.muzzle_flash_variant = 0.0

        self.direction = pygame.Vector2()
        self.navigation_direction = pygame.Vector2()

        self.navigation_time = 0.0
        self.angle = angle

        self.behaviour = Behaviour(allow_wander=not self.is_boss)

        self.ai_time = random.uniform(
            0.0,
            cfg.EnemySettings.AI_UPDATE_INTERVAL,
        )

        self.ai_elapsed = 0.0

        self.resources = resources
        self.offset_z = resources["offset_z"]

        self.animation_map = resources["animation_map"]
        self.animation_state = None
        self.animation_name = None
        self.animation = None

        self.sound_events = []

        self.idle_sound_timer = random.uniform(*cfg.EnemySettings.IDLE_SOUND_INTERVAL)

        self.set_animation("idle")

    def get_position(self):
        x, z = self.position

        return x, self.y, z

    def set_animation(self, state):
        if state == self.animation_state:
            return

        name = self.animation_map[state]
        resource = self.resources["animations"][name]

        self.animation = Animation(
            resource["data"],
            resource["settings"],
        )

        if state == "attack" and self.attack_type == "melee":
            self.animation.fps = combat.calculate_attack_fps(
                self.animation.fps,
                self.attack_rate,
            )

        self.animation_state = state
        self.animation_name = name

        self.solid = state != "death"

    def take_damage(self, damage):
        if self.dead or damage <= 0:
            return

        self.health = max(0, self.health - damage)

        if self.health == 0:
            self.dead = True
            self.set_animation("death")
            self.sound_events.append("death")
        else:
            self.sound_events.append("hit")

            if self.behaviour.state in ("idle", "wander"):
                self.behaviour.state = "chase"
                self.ai_time = 0.0
                self.navigation_time = 0.0

    def get_eye_position(self):
        x, z = self.position

        eye_y = self.y + self.height * cfg.EnemySettings.EYE_HEIGHT_RATIO

        return x, eye_y, z

    def update_navigation(
        self,
        dt,
        direction,
        check_collision,
        get_support_height,
    ):
        self.navigation_time -= dt

        if self.navigation_time > 0.0:
            return self.navigation_direction

        self.navigation_direction = get_navigation_direction(
            self,
            direction,
            check_collision,
            get_support_height,
        )

        self.navigation_time = cfg.EnemySettings.NAVIGATION_INTERVAL

        return self.navigation_direction

    def can_attack(
        self,
        target_position,
        target_height,
        target_eye_position,
        has_line_of_sight,
    ):
        eye_position = self.get_eye_position()

        if self.attack_type == "melee":
            distance = combat.calculate_melee_distance(
                self.get_position(),
                self.height,
                target_position,
                target_height,
            )

            attack_radius = cfg.EnemySettings.MELEE_ATTACK_RADIUS

        else:
            distance = combat.calculate_ranged_distance(
                eye_position,
                target_eye_position,
            )

            attack_radius = cfg.EnemySettings.RANGED_ATTACK_RADIUS

        if distance > attack_radius:
            return False

        return has_line_of_sight(
            eye_position,
            target_eye_position,
        )

    def update_attack(self, player_position):
        if self.behaviour.state != "attack":
            if self.animation_state == "attack":
                self.set_animation("idle")

            return

        direction = player_position - self.position

        if direction.length_squared() > 0:
            self.angle = math.atan2(-direction.x, -direction.y)

        self.navigation_time = 0.0

        self.set_animation("attack")

        if self.attack_type == "melee" and self.animation.finished:
            self.animation.reset()

    def apply_attack_damage(self, take_damage):
        damage = combat.calculate_damage(
            self.attack_damage,
            self.attack_accuracy,
        )

        if damage > 0:
            take_damage(damage, self.position)

    def update_melee_damage(
        self, previous_time, player_position, can_attack, take_damage
    ):
        resource = self.resources["animations"][self.animation_name]
        impact_frame = resource["settings"]["impact_frame"]

        impact = combat.has_animation_impact(
            previous_time,
            self.animation.elapsed_time,
            self.animation.fps,
            impact_frame,
        )

        if not impact:
            return

        if not can_attack():
            return

        within_angle = combat.is_within_attack_angle(
            self.position,
            self.angle,
            player_position,
            cfg.EnemySettings.MELEE_ATTACK_ANGLE,
        )

        if not within_angle:
            return

        self.apply_attack_damage(take_damage)

    def update_ranged_damage(self, can_attack, take_damage):
        if self.attack_timer > 0.0:
            return

        if not can_attack():
            return

        attack_interval = combat.calculate_attack_interval(self.attack_rate)

        self.attack_timer += attack_interval

        self.trigger_ranged_attack()

        self.apply_attack_damage(take_damage)

    def trigger_ranged_attack(self):
        self.sound_events.append("attack")

        if self.name == "elite":
            self.muzzle_flash_started = pygame.time.get_ticks()
            self.muzzle_flash_variant = random.random()

    def has_muzzle_flash(self):
        if self.dead or self.animation_state != "attack":
            return False

        if self.muzzle_flash_started is None:
            return False

        elapsed = (pygame.time.get_ticks() - self.muzzle_flash_started) / 1000.0

        return elapsed < cfg.MuzzleFlashSettings.ELITE_DURATION

    def is_attacking_melee(self):
        return (
            self.attack_type == "melee"
            and self.animation_state == "attack"
            and not self.animation.finished
        )

    def update(
        self,
        dt,
        check_collision,
        get_support_height,
        get_ceiling_height,
        player_body_position,
        player_height,
        player_eye_position,
        has_line_of_sight,
        take_damage,
        player_dead,
    ):
        previous_position = self.position.copy()

        player_x, _, player_z = player_body_position
        player_position = pygame.Vector2(player_x, player_z)

        def can_attack():
            if player_dead:
                return False

            return self.can_attack(
                player_body_position,
                player_height,
                player_eye_position,
                has_line_of_sight,
            )

        self.update_attack_timer(dt)

        self.update_behaviour(
            dt,
            player_position,
            player_eye_position,
            player_dead,
            has_line_of_sight,
            can_attack,
        )

        self.update_movement(
            dt,
            check_collision,
            get_support_height,
            get_ceiling_height,
        )
        self.update_movement_animation(previous_position)
        self.update_idle_sound(dt)

        previous_time = self.animation.elapsed_time

        sound_events = self.animation.update(dt)
        self.sound_events.extend(sound_events)

        self.update_damage(
            previous_time,
            player_position,
            can_attack,
            take_damage,
        )

    def update_manual(self, dt, get_support_height, get_ceiling_height):
        move_vertical(
            self,
            dt,
            get_support_height,
            get_ceiling_height,
        )

        if self.animation_state == "attack":
            if self.animation.finished:
                self.animation.reset()

            if self.attack_type == "ranged":
                self.update_attack_timer(dt)

                if self.attack_timer <= 0.0:
                    self.attack_timer += combat.calculate_attack_interval(
                        self.attack_rate
                    )

                    self.trigger_ranged_attack()

        sound_events = self.animation.update(dt)
        self.sound_events.extend(sound_events)

        self.update_idle_sound(dt)

    def update_idle_sound(self, dt):
        if self.dead:
            return

        if self.animation_state != "idle":
            return

        self.idle_sound_timer -= dt

        if self.idle_sound_timer > 0.0:
            return

        self.sound_events.append("idle")

        self.idle_sound_timer = random.uniform(*cfg.EnemySettings.IDLE_SOUND_INTERVAL)

    def update_attack_timer(self, dt):
        if self.attack_type == "ranged" and self.attack_timer > 0.0:
            self.attack_timer -= dt

    def update_behaviour(
        self,
        dt,
        player_position,
        player_eye_position,
        player_dead,
        has_line_of_sight,
        can_attack,
    ):
        if self.dead:
            return

        if player_dead and self.behaviour.state in ("chase", "attack"):
            self.behaviour.set_idle()
            self.direction = pygame.Vector2()
            self.navigation_time = 0.0
            self.set_animation("idle")

        if self.is_attacking_melee():
            self.ai_time = 0.0
            self.ai_elapsed = 0.0
            return

        self.ai_time -= dt
        self.ai_elapsed += dt

        if self.ai_time <= 0.0:

            def can_see_player():
                if player_dead:
                    return False

                return has_line_of_sight(
                    self.get_eye_position(),
                    player_eye_position,
                )

            self.direction = self.behaviour.update(
                self.ai_elapsed,
                self.position,
                self.angle,
                player_position,
                can_see_player,
                can_attack,
            )

            self.ai_time += cfg.EnemySettings.AI_UPDATE_INTERVAL
            self.ai_elapsed = 0.0

        self.update_attack(player_position)

    def update_movement(
        self,
        dt,
        check_collision,
        get_support_height,
        get_ceiling_height,
    ):
        moving = self.direction.length_squared() > 0
        can_move = self.animation_state in ("idle", "move")

        if moving and can_move:
            self.update_horizontal_movement(
                dt,
                check_collision,
                get_support_height,
            )

        move_vertical(
            self,
            dt,
            get_support_height,
            get_ceiling_height,
        )

    def update_horizontal_movement(
        self,
        dt,
        check_collision,
        get_support_height,
    ):
        direction = self.direction.normalize()

        if self.behaviour.state == "chase":
            direction = self.update_navigation(
                dt,
                direction,
                check_collision,
                get_support_height,
            )
        else:
            self.navigation_time = 0.0

        if direction.length_squared() == 0:
            return

        self.angle = math.atan2(-direction.x, -direction.y)

        displacement = direction * self.speed * dt

        move_horizontal(
            self,
            displacement,
            check_collision,
            get_support_height,
        )

    def update_damage(
        self,
        previous_time,
        player_position,
        can_attack,
        take_damage,
    ):
        if self.animation_state != "attack":
            return

        if self.attack_type == "melee":
            self.update_melee_damage(
                previous_time,
                player_position,
                can_attack,
                take_damage,
            )

        elif self.attack_type == "ranged":
            self.update_ranged_damage(
                can_attack,
                take_damage,
            )

    def update_movement_animation(self, previous_position):
        if self.animation_state not in ("idle", "move"):
            return

        distance = self.position.distance_to(previous_position)

        if distance > cfg.PhysicsSettings.COLLISION_EPSILON:
            self.set_animation("move")
        else:
            self.set_animation("idle")

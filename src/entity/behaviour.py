import math
import random

import pygame

from settings import EnemySettings


class Behaviour:
    def __init__(self, allow_wander=True):
        self.allow_wander = allow_wander
        self.state = "idle"
        self.remaining_time = random.uniform(*EnemySettings.IDLE_DURATION)

        self.direction = pygame.Vector2()

    def set_idle(self):
        self.state = "idle"

        self.remaining_time = random.uniform(*EnemySettings.IDLE_DURATION)

        self.direction = pygame.Vector2()

    def set_wander(self):
        self.state = "wander"

        self.remaining_time = random.uniform(*EnemySettings.WANDER_DURATION)

        angle = random.uniform(0.0, math.tau)

        self.direction = pygame.Vector2(
            -math.sin(angle),
            -math.cos(angle),
        )

    def detect_player(self, position, angle, player_position):
        offset = player_position - position

        distance = offset.length()

        if distance > EnemySettings.DETECTION_RADIUS:
            return False

        if distance == 0:
            return True

        forward = pygame.Vector2(
            -math.sin(angle),
            -math.cos(angle),
        )

        direction = offset.normalize()

        half_fov = EnemySettings.FIELD_OF_VIEW / 2
        minimum_dot = math.cos(math.radians(half_fov))

        return forward.dot(direction) >= minimum_dot

    def set_chase(self, position, player_position):
        self.state = "chase"

        self.direction = player_position - position

    def set_attack(self):
        self.state = "attack"

        self.direction = pygame.Vector2()

    def update(
        self,
        dt,
        position,
        angle,
        player_position,
        has_line_of_sight,
        can_attack,
    ):
        if self.state in ("chase", "attack"):
            distance = position.distance_to(player_position)

            if distance > EnemySettings.CHASE_RADIUS:
                self.set_idle()

            elif can_attack():
                self.set_attack()

            else:
                self.set_chase(position, player_position)

            return self.direction

        if self.detect_player(position, angle, player_position):
            if has_line_of_sight():
                if can_attack():
                    self.set_attack()
                else:
                    self.set_chase(position, player_position)

                return self.direction

        if not self.allow_wander:
            return self.direction

        self.remaining_time -= dt

        if self.remaining_time <= 0:
            if self.state == "idle":
                self.set_wander()
            elif self.state == "wander":
                self.set_idle()

        return self.direction

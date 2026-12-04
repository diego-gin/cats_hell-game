
import math
import pygame

from settings import (
    PLAYER_SPEED,
    PLAYER_RADIUS,
    MOUSE_SENSITIVITY,
    MOUSE_SENSITIVITY_Y,
    MAX_PITCH,
)


class Player:
    def __init__(self):
        self.position = pygame.Vector2(2.5, 4.5)
        self.angle = 0.0
        self.pitch = 0.0


    def rotate(self, mouse_dx, mouse_dy):
        self.angle += mouse_dx * MOUSE_SENSITIVITY
        self.angle %= math.tau

        self.pitch -= mouse_dy * MOUSE_SENSITIVITY_Y

        self.pitch = max(
            -MAX_PITCH,
            min(self.pitch, MAX_PITCH),
        )


    def can_move(self, position, check_collision):
        return not check_collision(
            position, PLAYER_RADIUS
        )


    def move(self, displacement, check_collision):
        next_position = self.position.copy()
        next_position.x += displacement.x

        if self.can_move(next_position, check_collision):
            self.position.x = next_position.x

        next_position = self.position.copy()
        next_position.y += displacement.y

        if self.can_move(next_position, check_collision):
            self.position.y = next_position.y


    def update(self, dt, keys, check_collision):
        forward = pygame.Vector2(math.cos(self.angle), math.sin(self.angle),)

        right = pygame.Vector2(-forward.y, forward.x,)

        direction = pygame.Vector2()

        if keys[pygame.K_w]:
            direction += forward

        if keys[pygame.K_s]:
            direction -= forward

        if keys[pygame.K_d]:
            direction += right

        if keys[pygame.K_a]:
            direction -= right

        if direction.length_squared() == 0:
            return

        direction = direction.normalize()
        displacement = direction * PLAYER_SPEED * dt

        self.move(displacement, check_collision)
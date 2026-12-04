
import math
import pygame

from raycasting import cast_ray

from settings import (
    INTERNAL_SIZE,
    FOV,
    SKY_COLOR,
    FLOOR_COLOR,
    WALL_COLOR,
    CROSSHAIR_COLOR,
)


class Renderer:
    def __init__(self):
        self.width, self.height = INTERNAL_SIZE

        half_fov = math.radians(FOV / 2)

        self.plane_scale = math.tan(half_fov)
        self.projection_distance = (
            self.width / 2
        ) / self.plane_scale

    def render(self, canvas, position, angle, pitch, is_solid):
        horizon = int(self.height / 2 + pitch)

        self.render_background(canvas, horizon)

        forward_x = math.cos(angle)
        forward_y = math.sin(angle)

        plane_x = -forward_y * self.plane_scale
        plane_y = forward_x * self.plane_scale

        for column in range(self.width):
            camera_x = 2 * (column + 0.5) / self.width - 1

            ray_x = forward_x + plane_x * camera_x
            ray_y = forward_y + plane_y * camera_x

            result = cast_ray(
                position,
                (ray_x, ray_y),
                is_solid,
            )

            if result is None:
                continue

            distance, side = result

            self.render_wall(
                canvas,
                column,
                distance,
                side,
                horizon,
            )

        self.render_crosshair(canvas)

    def render_background(self, canvas, horizon):
        canvas.fill(SKY_COLOR)

        floor_rect = pygame.Rect(
            0,
            horizon,
            self.width,
            self.height - horizon,
        )

        pygame.draw.rect(
            canvas,
            FLOOR_COLOR,
            floor_rect,
        )

    def render_wall(self, canvas, column, distance, side, horizon):
        distance = max(distance, 0.001)

        wall_height = self.projection_distance / distance

        top = int(horizon - wall_height / 2)
        bottom = int(horizon + wall_height / 2)

        color = WALL_COLOR

        if side == 1:
            color = tuple(int(value * 0.7) for value in color)

        top = max(top, 0)
        bottom = min(bottom, self.height - 1)

        if top <= bottom:
            pygame.draw.line(
                canvas,
                color,
                (column, top),
                (column, bottom),
            )

    def render_crosshair(self, canvas):
        x = self.width // 2
        y = self.height // 2

        pygame.draw.line(
            canvas,
            CROSSHAIR_COLOR,
            (x - 3, y),
            (x + 3, y),
        )

        pygame.draw.line(
            canvas,
            CROSSHAIR_COLOR,
            (x, y - 3),
            (x, y + 3),
        )
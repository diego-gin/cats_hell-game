
import math
import pygame

from raycasting import cast_ray

from settings import (
    INTERNAL_SIZE,
    FOV,
    SKY_COLOR,
    FLOOR_COLOR,
    WALL_COLOR,
    SURFACE_COLOR,
    CROSSHAIR_COLOR,
    CAMERA_HEIGHT,
)


class Renderer:
    def __init__(self):
        self.width, self.height = INTERNAL_SIZE

        half_fov = math.radians(FOV / 2)

        self.plane_scale = math.tan(half_fov)
        self.projection_distance = (
            self.width / 2
        ) / self.plane_scale

    def project_height(self, height, distance, horizon):
        distance = max(distance, 0.001)

        projection_scale = self.projection_distance / distance
        relative_height = height - CAMERA_HEIGHT

        screen_y = horizon - relative_height * projection_scale

        return int(screen_y)

    def draw_column(self, canvas, column, start, end, color):
        top = max(min(start, end), 0)
        bottom = min(max(start, end), self.height - 1)

        if top <= bottom:
            pygame.draw.line(
                canvas,
                color,
                (column, top),
                (column, bottom),
            )

    def render_background(self, canvas, horizon):
        canvas.fill(SKY_COLOR)

        floor_start = max(0, min(horizon, self.height))

        floor_rect = pygame.Rect(
            0,
            floor_start,
            self.width,
            self.height - floor_start,
        )

        pygame.draw.rect(
            canvas,
            FLOOR_COLOR,
            floor_rect,
        )

    def render_wall(self, canvas, column, distance,
                    side, lower_height, upper_height, horizon):

        top = self.project_height(
            upper_height, distance, horizon
        )

        bottom = self.project_height(
            lower_height, distance, horizon
        )

        color = WALL_COLOR

        if side == 1:
            color = tuple(int(value * 0.7) for value in color)

        self.draw_column(
            canvas, column, top, bottom, color
        )

    def render_surface(self, canvas, column, entry_distance,
                    exit_distance, height, horizon):

        if height >= CAMERA_HEIGHT:
            return

        start = self.project_height(
            height, entry_distance, horizon
        )

        end = self.project_height(
            height, exit_distance, horizon
        )

        color = SURFACE_COLOR

        if height == 0:
            color = FLOOR_COLOR

        self.draw_column(
            canvas, column, start, end, color
        )

    def render_segments(self, canvas, column, segments, horizon):
        for index in range(len(segments) - 1, -1, -1):
            segment = segments[index]

            entry, exit_, side, height = segment

            self.render_surface(
                canvas,
                column,
                entry,
                exit_,
                height,
                horizon,
            )

            if index == 0:
                continue

            previous_segment = segments[index - 1]
            previous_height = previous_segment[3]

            if height > previous_height:
                self.render_wall(
                    canvas,
                    column,
                    entry,
                    side,
                    previous_height,
                    height,
                    horizon,
                )        

    def render_crosshair(self, canvas):
        x = self.width // 2
        y = self.height // 2

        pygame.draw.line(canvas, CROSSHAIR_COLOR, (x - 3, y), (x + 3, y),)

        pygame.draw.line(canvas, CROSSHAIR_COLOR, (x, y - 3), (x, y + 3),)

    def render(self, canvas, position, angle, pitch,
            get_height, contains):

        pitch_radians = math.radians(pitch)

        vertical_offset = (
            math.tan(pitch_radians) * self.projection_distance
        )

        horizon = int(self.height / 2 + vertical_offset)

        self.render_background(canvas, horizon)

        forward_x = math.cos(angle)
        forward_y = math.sin(angle)

        plane_x = -forward_y * self.plane_scale
        plane_y = forward_x * self.plane_scale

        for column in range(self.width):
            camera_x = 2 * (column + 0.5) / self.width - 1

            ray_x = forward_x + plane_x * camera_x
            ray_y = forward_y + plane_y * camera_x

            segments = cast_ray(
                position,
                (ray_x, ray_y),
                get_height,
                contains,
            )

            self.render_segments(
                canvas,
                column,
                segments,
                horizon,
            )

        self.render_crosshair(canvas)        

     
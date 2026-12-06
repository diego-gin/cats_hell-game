
import pygame

from collision import (
    get_collision_correction,
    circle_intersects_polygon,
)


class World:
    def __init__(self):
        self.width = 10
        self.height = 9

        self.obstacles = self.create_obstacles()

        self.sky = "city_dusk"

        self.lighting = {
            "luminosity": 0.65,
            "light_color": (255, 208, 160),
        }

        self.fog = {
            "enabled": True,
            "color": (0, 0, 0),
            "start": 1.0,
            "end": 8.0,
            "intensity": 1.0,
        }


    def create_obstacle(self, points, height):
        polygon = tuple(pygame.Vector2(point) for point in points)

        return {
            "polygon": polygon,
            "height": height,
        }


    def create_obstacles(self):
        obstacles = [
            self.create_obstacle(
                [(0, 0), (10, 0), (10, 1), (0, 1)],
                3.0,
            ),
            self.create_obstacle(
                [(0, 8), (10, 8), (10, 9), (0, 9)],
                3.0,
            ),
            self.create_obstacle(
                [(0, 1), (1, 1), (1, 8), (0, 8)],
                3.0,
            ),
            self.create_obstacle(
                [(9, 1), (10, 1), (10, 8), (9, 8)],
                3.0,
            ),
            self.create_obstacle(
                [(3, 2), (5, 2), (5, 4), (3, 4)],
                4.0,
            ),
            self.create_obstacle(
                [(6, 5), (8, 5), (8, 7), (6, 7)],
                2.0,
            ),
            self.create_obstacle(
                [(2, 6), (3, 6), (3, 7), (2, 7)],
                0.1,
            ),
            self.create_obstacle(
                [(3, 6), (4, 6), (4, 7), (3, 7)],
                0.4,                
            ),
            self.create_obstacle(
                [(6, 2), (8, 2), (8, 3), (7, 3), (7, 4), (6, 3),],
                1.5,
            ),
        ]

        return obstacles


    def check_collision(self, position, radius, z):
        for obstacle in self.obstacles:
            height = obstacle["height"]

            if z >= height:
                continue

            polygon = obstacle["polygon"]

            correction = get_collision_correction(
                position, radius, polygon
            )

            if correction is not None:
                return correction

        return None


    def get_support_height(self, position, radius, z):
        support_height = 0.0

        for obstacle in self.obstacles:
            height = obstacle["height"]

            if height > z:
                continue

            if height <= support_height:
                continue

            polygon = obstacle["polygon"]

            if circle_intersects_polygon(position, radius, polygon):
                support_height = height

        return support_height    
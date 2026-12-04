
import pygame

from collision import circle_intersects_polygon


class World:
    def __init__(self):
        self.grid = [
            [3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 0, 0, 4, 4, 0, 0, 0, 0, 3],
            [3, 0, 0, 4, 4, 0, 0, 0, 0, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 0, 0, 0, 0, 0, 2, 2, 0, 3],
            [3, 0, 0.2, 0.4, 0, 0, 2, 2, 0, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        ]

        self.fog = {
            "enabled": True,
            "color": (0, 0, 0),
            "start": 1.0,
            "end": 8.0,
            "intensity": 1.0,
        }

        self.width = len(self.grid[0])
        self.height = len(self.grid)

        self.polygons = self.create_collision_polygons()


    def create_collision_polygons(self):
        polygons = []

        for y, row in enumerate(self.grid):
            for x, height in enumerate(row):
                if height <= 0:
                    continue

                polygon = (
                    pygame.Vector2(x, y),
                    pygame.Vector2(x + 1, y),
                    pygame.Vector2(x + 1, y + 1),
                    pygame.Vector2(x, y + 1),
                )

                polygons.append(polygon)

        return polygons        


    def contains(self, x, y):
        return (
            0 <= x < self.width
            and 0 <= y < self.height
        )


    def check_collision(self, position, radius):
        x, y = position

        if not self.contains(x, y):
            return True

        for polygon in self.polygons:
            if circle_intersects_polygon(
                position, radius, polygon
            ):
                return True

        return False
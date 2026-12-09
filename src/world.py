
import pygame

from collision import (
    get_collision_correction,
    circle_intersects_polygon,
    get_circle_collision_correction,
    get_segment_intersection,
    point_in_polygon,
)


class World:
    def __init__(self):
        self.width = 10
        self.height = 9

        self.obstacles = self.create_obstacles()

        self.entities = []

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


    def check_obstacle_collision(self, position, radius, z):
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


    def check_collision(self, entity, position, radius, z):
        correction = self.check_obstacle_collision(
            position, radius, z
        )

        if correction is not None:
            return correction

        if not entity.solid:
            return None

        return self.check_entity_collision(
            entity, position, radius, z
        )


    def check_entity_collision(self, entity, position, radius, z):
        top = z + entity.height

        for other in self.entities:
            if other is entity or not other.solid:
                continue

            other_top = other.z + other.height

            if z >= other_top or top <= other.z:
                continue

            correction = get_circle_collision_correction(
                position,
                radius,
                other.position,
                other.radius,
            )

            if correction is not None:
                return correction

        return None


    def has_line_of_sight(self, start, end):
        start_x, start_y, start_z = start
        end_x, end_y, end_z = end

        start_position = pygame.Vector2(start_x, start_y)
        end_position = pygame.Vector2(end_x, end_y)

        height_difference = end_z - start_z

        for obstacle in self.obstacles:
            height = obstacle["height"]
            polygon = obstacle["polygon"]

            if min(start_z, end_z) > height:
                continue

            if start_z <= height:
                if point_in_polygon(start_position, polygon):
                    return False

            if end_z <= height:
                if point_in_polygon(end_position, polygon):
                    return False

            previous = polygon[-1]

            for current in polygon:
                intersection = get_segment_intersection(
                    start_position,
                    end_position,
                    previous,
                    current,
                )

                if intersection is not None:
                    intersection_z = (
                        start_z + height_difference * intersection
                    )

                    if 0.0 <= intersection_z <= height:
                        return False

                previous = current

        return True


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
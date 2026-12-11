
import math

from settings import RenderSettings


class BloodPool:
    def __init__(self):
        self.reset()


    def reset(self):
        self.elapsed_time = 0.0
        self.radius = 0.0
        self.position = None
        self.settings = {}


    def configure(self, settings):
        self.reset()
        self.settings = settings


    def update(self, dt, position, angle, finished, grounded):
        if not finished or not grounded:
            return

        self.elapsed_time += dt

        self.update_radius()
        self.update_position(position, angle)


    def update_radius(self):
        growth_time = RenderSettings.BLOOD_POOL_GROWTH_TIME

        progress = min(self.elapsed_time / growth_time, 1.0)

        base_radius = self.settings.get("blood_pool_radius", RenderSettings.BLOOD_POOL_RADIUS,)

        self.radius = base_radius * progress


    def update_position(self, position, angle):
        offset_x = self.settings.get("blood_pool_offset_x", 0.0)
        offset_y = self.settings.get("blood_pool_offset_y", 0.0)

        cos_angle = math.cos(angle)
        sin_angle = math.sin(angle)

        x, y, z = position

        x += cos_angle * offset_y - sin_angle * offset_x
        y += sin_angle * offset_y + cos_angle * offset_x

        self.position = (x, y, z)

import math

from settings import DeathSettings


class DeathCamera:
    def __init__(self, position, angle, pitch):
        self.initial_position = position
        self.initial_angle = angle
        self.initial_pitch = pitch

        self.elapsed_time = 0.0
        self.finished = False

        self.position = position
        self.angle = angle
        self.pitch = pitch


    def update(self, dt, target_position, has_line_of_sight):
        self.elapsed_time += dt

        progress = self.elapsed_time / DeathSettings.CAMERA_DURATION
        progress = min(progress, 1.0)

        smooth = progress * progress * (3.0 - 2.0 * progress)

        self.update_position(smooth, target_position)

        self.resolve_collision(target_position, has_line_of_sight)

        self.update_rotation(smooth, target_position)

        self.finished = progress >= 1.0


    def update_position(self, progress, target_position):
        target_x, target_y, target_z = target_position
        _, _, initial_z = self.initial_position

        angle_offset = math.radians(DeathSettings.CAMERA_ANGLE_OFFSET)

        orbit_angle = self.initial_angle + (
            math.pi * (1.0 - progress)
            + angle_offset * progress
        )

        distance = DeathSettings.CAMERA_DISTANCE * progress

        x = target_x + math.cos(orbit_angle) * distance
        y = target_y + math.sin(orbit_angle) * distance

        final_z = target_z + DeathSettings.CAMERA_HEIGHT
        z = initial_z + (final_z - initial_z) * progress

        self.position = (x, y, z)


    def resolve_collision(self, target_position, has_line_of_sight):
        target_x, target_y, target_z = target_position
        camera_x, camera_y, camera_z = self.position

        origin = (target_x, target_y, target_z + 0.1)

        if has_line_of_sight(origin, self.position):
            return

        dx = camera_x - target_x
        dy = camera_y - target_y

        distance = math.hypot(dx, dy)
        original_distance = distance

        if distance == 0.0:
            return

        direction_x = dx / distance
        direction_y = dy / distance

        while distance > 0.0:
            distance = max(0.0, distance - DeathSettings.CAMERA_COLLISION_STEP,)

            x = target_x + direction_x * distance
            y = target_y + direction_y * distance

            distance_ratio = distance / original_distance

            height = camera_z - target_z
            z = target_z + height * distance_ratio

            position = (x, y, z)

            if has_line_of_sight(origin, position):
                self.position = position
                return

        self.position = (target_x, target_y, camera_z)


    def update_rotation(self, progress, target_position):
        angle_offset = math.radians(DeathSettings.CAMERA_ANGLE_OFFSET)
        yaw_offset = math.radians(DeathSettings.CAMERA_YAW_OFFSET)

        rotation = math.pi - angle_offset - yaw_offset

        self.angle = self.initial_angle - rotation * progress

        camera_x, camera_y, camera_z = self.position
        target_x, target_y, target_z = target_position

        dx = target_x - camera_x
        dy = target_y - camera_y
        dz = target_z - camera_z

        distance = math.hypot(dx, dy)

        target_pitch = math.degrees(math.atan2(dz, distance))
        target_pitch += DeathSettings.CAMERA_PITCH_OFFSET

        self.pitch = self.initial_pitch + (target_pitch - self.initial_pitch) * progress

        
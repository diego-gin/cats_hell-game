import math

from settings import CinematicSettings


class CinematicCamera:
    def __init__(self, position, angle, pitch, focus_position=None, yaw_offset=0.0,):
        self.settings = CinematicSettings

        self.yaw_offset = yaw_offset

        self.focus_position = focus_position

        self.initial_position = position
        self.initial_angle = angle
        self.initial_pitch = pitch

        self.position = position
        self.angle = angle
        self.pitch = pitch

        self.elapsed_time = 0.0
        self.finished = False

        self.orbit_angle = None
        self.distance = self.settings.DISTANCE

    def get_position(self, target, angle, distance, height):
        x, y, z = target

        return (
            x - math.sin(angle) * distance,
            y + height,
            z - math.cos(angle) * distance,
        )

    def find_position(self, target, has_line_of_sight):
        x, y, z = target

        origin = (x, y + 0.1, z)

        angle_offset = math.radians(self.settings.ANGLE_OFFSET)
        initial_angle = self.initial_angle - angle_offset

        focus = self.focus_position

        if focus is not None:
            dx = focus[0] - x
            dz = focus[2] - z

            if math.hypot(dx, dz) > 0.001:
                initial_angle = math.atan2(dx, dz)

        distance = self.settings.DISTANCE
        height = self.settings.HEIGHT

        step = 5
        distance_step = 0.05
        min_distance = 0.3

        offsets = list(range(0, 360, step))

        if focus is not None:
            offsets = [0]

            for offset in range(step, 180, step):
                offsets.extend((offset, -offset))

            offsets.append(180)

        while distance >= min_distance:
            for offset in offsets:
                angle = initial_angle + math.radians(offset)

                position = self.get_position(
                    target,
                    angle,
                    distance,
                    height,
                )

                if not has_line_of_sight(origin, position):
                    continue

                if focus is not None:
                    focus_origin = (
                        focus[0],
                        focus[1] + 0.1,
                        focus[2],
                    )

                    if not has_line_of_sight(position, focus_origin):
                        continue

                self.orbit_angle = angle
                self.distance = distance

                return True

            distance -= distance_step

        if self.focus_position is not None:
            self.focus_position = None

            return self.find_position(target, has_line_of_sight)

        return False

    def update(self, dt, target_position, has_line_of_sight):
        if self.orbit_angle is None:
            if not self.find_position(target_position, has_line_of_sight):
                return

        self.elapsed_time += dt

        progress = min(
            self.elapsed_time / self.settings.DURATION,
            1.0,
        )

        smooth = progress * progress * (3.0 - 2.0 * progress)

        self.update_position(smooth, target_position, has_line_of_sight)

        self.update_rotation(smooth, target_position)

        self.finished = progress >= 1.0

    def update_position(self, progress, target, has_line_of_sight):
        start_angle = self.initial_angle - math.pi

        angle_difference = self.orbit_angle - start_angle

        angle = start_angle + angle_difference * progress
        distance = self.distance * progress

        initial_height = self.initial_position[1] - target[1]

        height_difference = self.settings.HEIGHT - initial_height

        height = initial_height + height_difference * progress

        position = self.get_position(target, angle, distance, height)

        x, y, z = target
        origin = (x, y + 0.1, z)

        if has_line_of_sight(origin, position):
            if has_line_of_sight(self.position, position):
                self.position = position

    def update_rotation(self, progress, target):
        camera_x, camera_y, camera_z = self.position
        target_x, target_y, target_z = target

        dx = target_x - camera_x
        dy = target_y - camera_y
        dz = target_z - camera_z

        distance = math.hypot(dx, dz)

        if distance > 0.001:
            target_angle = math.atan2(-dx, -dz)

            target_angle -= math.radians(self.yaw_offset)

            difference = target_angle - self.initial_angle

            difference = ((difference + math.pi) % math.tau) - math.pi

            self.angle = self.initial_angle + difference * progress

        target_pitch = math.degrees(math.atan2(dy, distance))

        target_pitch += self.settings.PITCH_OFFSET

        self.pitch = self.initial_pitch + (target_pitch - self.initial_pitch) * progress

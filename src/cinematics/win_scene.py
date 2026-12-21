from settings import WinSettings

from .cinematic_camera import CinematicCamera


class WinScene:
    def __init__(self):
        self.camera = None
        self.elapsed_time = 0.0
        self.opacity = 0.0
        self.finished = False

    def can_start(self, player, enemies):
        if player.dead:
            return False

        bosses = [enemy for enemy in enemies if enemy.is_boss]

        return bool(bosses) and all(boss.dead for boss in bosses)

    def start(self, player, enemies):
        player.weapons.cancel_actions()

        player.aiming = False
        player.aim_progress = 0.0

        player.start_animation("win")

        boss = next(enemy for enemy in enemies if enemy.is_boss and enemy.dead)

        self.camera = CinematicCamera(
            player.get_camera_position(),
            player.angle,
            player.pitch,
            focus_position=boss.get_position(),
        )

    def update(
        self,
        dt,
        player,
        enemies,
        has_line_of_sight,
        get_support_height,
        get_ceiling_height,
    ):
        player.update_cinematic(
            dt,
            get_support_height,
            get_ceiling_height,
        )

        self.camera.update(
            dt,
            player.get_position(),
            has_line_of_sight,
        )

        for enemy in enemies:
            if enemy.dead:
                enemy.animation.update(dt)

        if not self.camera.finished:
            return

        self.elapsed_time += dt

        fade_time = self.elapsed_time - WinSettings.HOLD_DURATION

        if fade_time <= 0.0:
            return

        progress = fade_time / WinSettings.FADE_DURATION

        self.opacity = min(progress, 1.0)
        self.finished = self.opacity >= 1.0

    def get_camera_data(self):
        return (
            self.camera.position,
            self.camera.angle,
            self.camera.pitch,
        )

    def render(self, canvas):
        alpha = int(255 * self.opacity)

        canvas.fill((0, 0, 0, alpha))

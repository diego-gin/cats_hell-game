import pygame

from settings import MenuSettings

from menus.death_menu import DeathMenu
from .cinematic_camera import CinematicCamera


class DeathScene:
    def __init__(self, play_sound):
        self.menu = DeathMenu(play_sound)

        self.camera = None
        self.fade_time = 0.0
        self.interface_active = False

    def start(self, player):
        self.camera = CinematicCamera(
            player.get_camera_position(),
            player.angle,
            player.pitch,
            yaw_offset=-5.0,
        )

    def update(self, dt, player, has_line_of_sight):
        if self.camera is None:
            self.start(player)

        self.camera.update(
            dt,
            player.get_position(),
            has_line_of_sight,
        )

        if self.interface_active:
            return

        if not self.camera.finished:
            return

        if not player.animation.finished:
            return

        duration = MenuSettings.Death.FADE_DURATION

        self.fade_time = min(
            self.fade_time + dt,
            duration,
        )

        if self.fade_time >= duration:
            self.interface_active = True
            pygame.mouse.set_relative_mode(False)

    def get_camera_data(self):
        return (
            self.camera.position,
            self.camera.angle,
            self.camera.pitch,
        )

    def handle_event(self, event, mouse_position):
        if not self.interface_active:
            return None

        return self.menu.handle_event(event, mouse_position)

    def render(self, canvas):
        self.menu.render(
            canvas,
            self.fade_time,
            self.interface_active,
        )

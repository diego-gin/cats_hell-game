
from settings import MenuSettings
from .navigation import Navigation


class Menu:
    def __init__(self, play_sound):
        self.navigation = Navigation(
            ("PLAY", "EXIT"),
            MenuSettings.Main,
            play_sound,
        )


    def handle_event(self, event, mouse_position):
        return self.navigation.handle_event(
            event, mouse_position
        )


    def render(self, canvas):
        self.navigation.render(canvas)
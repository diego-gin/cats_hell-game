import pygame

from settings import MenuSettings

from ui.menu_layout import MenuLayout
from ui.navigation import Navigation


class ControlsMenu:
    CONTROLS = (
        ("MOVE", "W A S D"),
        ("LOOK", "MOUSE"),
        ("JUMP", "SPACE"),
        ("CROUCH", "LEFT CTRL"),
        ("SPRINT", "LEFT SHIFT"),
        ("ATTACK", "LEFT MOUSE"),
        ("AIM", "RIGHT MOUSE"),
        ("SWITCH WEAPON", "Q"),
        ("RELOAD", "R"),
        ("FULLSCREEN", "F11"),
        ("PAUSE", "ESC"),
    )

    def __init__(self, play_sound):
        self.style = MenuSettings.Controls
        self.layout = MenuLayout(self.style)

        self.font = pygame.font.Font(None, self.style.FONT_SIZE)

        self.title_font = pygame.font.Font(None, self.style.TITLE_FONT_SIZE)

        self.background = self.create_background()

        self.navigation = Navigation(
            ("BACK",),
            self.style,
            play_sound,
            (self.layout.footer_position,),
        )

    def create_background(self):
        background = pygame.Surface((self.layout.width, self.layout.height))

        background.fill(self.style.BACKGROUND_COLOR)

        title = self.title_font.render("CONTROLS", False, self.style.TITLE_COLOR)

        background.blit(
            title,
            title.get_rect(center=self.layout.title_position),
        )

        count = (len(self.CONTROLS) + 1) // 2

        columns = (
            self.CONTROLS[:count],
            self.CONTROLS[count:],
        )

        column_positions = self.layout.get_column_positions(
            len(columns),
            self.style.CONTENT_WIDTH,
            self.style.COLUMN_GAP,
        )

        for x, controls in zip(column_positions, columns):
            positions = self.layout.get_content_positions(len(controls))

            for (action, key), y in zip(controls, positions):
                action_surface = self.font.render(action, False, self.style.LABEL_COLOR)

                key_surface = self.font.render(key, False, self.style.ACTIVE_COLOR)

                background.blit(
                    action_surface,
                    action_surface.get_rect(midleft=(x, y)),
                )

                background.blit(
                    key_surface,
                    key_surface.get_rect(midleft=(x + self.style.KEY_OFFSET_X, y)),
                )

        return background

    def handle_event(self, event, mouse_position):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return "BACK"

        return self.navigation.handle_event(
            event,
            mouse_position,
        )

    def render(self, canvas):
        canvas.blit(self.background, (0, 0))
        self.navigation.render(canvas)

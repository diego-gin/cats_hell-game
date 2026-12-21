import pygame

from settings import MenuSettings, DisplaySettings

from ui.bar import render_bar
from ui.menu_layout import MenuLayout


class OptionsMenu:
    def __init__(self, play_sound):
        self.style = MenuSettings.Options
        self.layout = MenuLayout(self.style)
        self.play_sound = play_sound

        self.font = pygame.font.Font(
            None,
            self.style.FONT_SIZE,
        )

        self.title_font = pygame.font.Font(
            None,
            self.style.TITLE_FONT_SIZE,
        )

        self.label_x = self.layout.get_content_left(self.style.CONTENT_WIDTH)

        x = self.label_x + self.style.CONTROL_OFFSET_X

        self.row_positions = self.layout.get_content_positions(4)

        y1, y2, y3, y4 = self.row_positions

        self.sliders = {
            "master_volume": pygame.Rect(
                (0, 0),
                self.style.SLIDER_SIZE,
            ),
            "music_volume": pygame.Rect(
                (0, 0),
                self.style.SLIDER_SIZE,
            ),
        }

        self.sliders["master_volume"].midleft = (x, y1)
        self.sliders["music_volume"].midleft = (x, y2)

        self.resolution_rect = pygame.Rect(
            (0, 0),
            self.style.RESOLUTION_SIZE,
        )

        self.resolution_rect.midleft = (x, y3)

        size = self.style.CHECKBOX_SIZE

        self.fullscreen_rect = pygame.Rect(0, 0, size, size)

        self.fullscreen_rect.midleft = (
            self.resolution_rect.right + self.style.CONTROL_GAP,
            y3,
        )

        self.blood_rect = pygame.Rect(
            (0, 0),
            self.style.BLOOD_SIZE,
        )

        self.blood_rect.midleft = (x, y4)

        self.back_text = self.font.render("BACK", False, self.style.ACTIVE_COLOR)

        self.back_rect = self.back_text.get_rect(center=self.layout.footer_position)

        self.slider_hitboxes = {
            key: rect.inflate(0, self.style.SLIDER_HITBOX_PADDING)
            for key, rect in self.sliders.items()
        }

        self.fullscreen_hitbox = self.fullscreen_rect.copy()
        self.fullscreen_hitbox.width += self.style.FULLSCREEN_HITBOX_EXTRA

        inset = self.style.CHECKBOX_INSET

        self.fullscreen_inner = self.fullscreen_rect.inflate(-inset * 2, -inset * 2)

        self.background = self.create_background()

        self.dragging = None

    def create_background(self):
        background = pygame.Surface((self.layout.width, self.layout.height))

        background.fill(self.style.BACKGROUND_COLOR)

        title = self.title_font.render("OPTIONS", False, self.style.TITLE_COLOR)

        background.blit(
            title,
            title.get_rect(center=self.layout.title_position),
        )

        labels = (
            "MASTER VOLUME",
            "MUSIC",
            "RESOLUTION",
            "BLOOD",
        )

        for label, y in zip(labels, self.row_positions):
            self.render_text(background, label, (self.label_x, y))

        pygame.draw.rect(
            background,
            self.style.ACTIVE_COLOR,
            self.fullscreen_rect,
            1,
        )

        self.render_text(
            background,
            "FULLSCREEN",
            (
                self.fullscreen_rect.right + self.style.FULLSCREEN_LABEL_GAP,
                self.fullscreen_rect.centery,
            ),
        )

        background.blit(self.back_text, self.back_rect)

        return background

    def reset(self):
        self.dragging = None

    def update_slider(self, key, mouse_position):
        rect = self.sliders[key]

        progress = (mouse_position[0] - rect.x) / rect.width

        progress = max(0.0, min(1.0, progress))

        return key, round(progress, 2)

    def handle_event(self, event, mouse_position, settings):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.reset()
                return "back", None

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                self.reset()

        if mouse_position is None:
            return None

        if event.type == pygame.MOUSEMOTION:
            if self.dragging is not None:
                return self.update_slider(
                    self.dragging,
                    mouse_position,
                )

        if event.type != pygame.MOUSEBUTTONDOWN:
            return None

        if event.button != 1:
            return None

        for key, hitbox in self.slider_hitboxes.items():

            if hitbox.collidepoint(mouse_position):
                self.dragging = key

                return self.update_slider(
                    key,
                    mouse_position,
                )

        if self.resolution_rect.collidepoint(mouse_position):
            resolutions = DisplaySettings.RESOLUTIONS
            current = tuple(settings["resolution"])

            index = resolutions.index(current)
            index = (index + 1) % len(resolutions)

            return "resolution", list(resolutions[index])

        if self.fullscreen_hitbox.collidepoint(mouse_position):
            return "fullscreen", not settings["fullscreen"]

        if self.blood_rect.collidepoint(mouse_position):
            return "blood", not settings["blood"]

        if self.back_rect.collidepoint(mouse_position):
            return "back", None

        return None

    def render_text(self, canvas, text, position, color=None):
        if color is None:
            color = self.style.LABEL_COLOR

        surface = self.font.render(text, False, color)

        rect = surface.get_rect(midleft=position)

        canvas.blit(surface, rect)

    def render_slider(self, canvas, key, value):
        rect = self.sliders[key]

        render_bar(canvas, rect, value)

        percentage = f"{round(value * 100)}%"

        self.render_text(
            canvas,
            percentage,
            (rect.right + self.style.PERCENTAGE_GAP, rect.centery),
            self.style.ACTIVE_COLOR,
        )

    def render(self, canvas, settings):
        canvas.blit(self.background, (0, 0))

        for key in self.sliders:
            self.render_slider(canvas, key, settings[key])

        width, height = settings["resolution"]

        self.render_text(
            canvas,
            f"{width} x {height}",
            self.resolution_rect.midleft,
            self.style.ACTIVE_COLOR,
        )

        if settings["fullscreen"]:
            pygame.draw.rect(
                canvas,
                self.style.ACTIVE_COLOR,
                self.fullscreen_inner,
            )

        blood = "ON" if settings["blood"] else "OFF"

        self.render_text(
            canvas,
            blood,
            self.blood_rect.midleft,
            self.style.ACTIVE_COLOR,
        )

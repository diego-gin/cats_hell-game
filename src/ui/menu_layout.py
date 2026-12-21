import pygame

from settings import DisplaySettings


class MenuLayout:
    def __init__(self, settings):
        self.settings = settings
        self.width, self.height = DisplaySettings.INTERNAL_RESOLUTION

        self.center_x = self.width // 2
        self.center_y = self.height // 2

        self.title_y = round(self.height * settings.TITLE_POSITION_Y)
        self.footer_y = round(self.height * settings.FOOTER_POSITION_Y)

        self.content_y = (self.title_y + self.footer_y) / 2 + settings.CONTENT_OFFSET_Y

        self.title_position = (self.center_x, self.title_y)
        self.footer_position = (self.center_x, self.footer_y)

    def get_content_positions(self, count):
        spacing = self.settings.CONTENT_SPACING
        content_height = max(0, count - 1) * spacing
        start_y = self.content_y - content_height / 2

        return [round(start_y + index * spacing) for index in range(count)]

    def get_button_positions(self, options, footer=None):
        count = len(options) - int(footer in options)
        content_positions = iter(self.get_content_positions(count))

        return [
            (
                self.footer_position
                if option == footer
                else (self.center_x, next(content_positions))
            )
            for option in options
        ]

    def get_content_left(self, width):
        return round((self.width - width) / 2)

    def get_column_positions(self, count, width, gap):
        left = self.get_content_left(width)
        column_width = (width - (count - 1) * gap) / count

        return [round(left + index * (column_width + gap)) for index in range(count)]

    def get_panel_rect(self, size):
        rect = pygame.Rect((0, 0), size)
        rect.center = (self.center_x, self.center_y)

        return rect

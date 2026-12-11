
class Button:
    def __init__(self, label, font, settings, position, play_sound):
        self.label = label
        self.selected = False

        self.play_sound = play_sound

        self.normal_text = font.render(label, False, settings.BUTTON_COLOR)

        self.hover_text = font.render(label, False, settings.BUTTON_HOVER_COLOR)

        self.rect = self.normal_text.get_rect(center=position)


    def set_selected(self, selected):
        if selected and not self.selected:
            self.play_sound("hover")

        self.selected = selected


    def confirm(self):
        self.play_sound("confirm")

        return self.label


    def render(self, canvas):
        if self.selected:
            text = self.hover_text
        else:
            text = self.normal_text

        canvas.blit(text, self.rect)
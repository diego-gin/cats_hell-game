
import pygame

from menu import Menu
from settings import (
    WINDOW_SIZE,
    INTERNAL_SIZE,
    FPS,
    TITLE,
    BACKGROUND_COLOR,
)


class Game:
    def __init__(self):
        pygame.init()

        self.running = True
        self.fullscreen = False

        self.screen = pygame.display.set_mode(WINDOW_SIZE)
        self.canvas = pygame.Surface(INTERNAL_SIZE)
        self.clock = pygame.time.Clock()

        pygame.display.set_caption(TITLE)

        self.state = "menu"
        self.menu = Menu()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen

        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(WINDOW_SIZE)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()

            if self.state == "menu":
                action = self.menu.handle_event(event)

                if action == "PLAY":
                    self.state = "gameplay"

                elif action == "EXIT":
                    self.running = False

            elif self.state == "gameplay":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.state = "menu"

    def update(self):
        pass

    def render(self):
        self.canvas.fill(BACKGROUND_COLOR)

        if self.state == "menu":
            self.menu.render(self.canvas)

        screen_size = self.screen.get_size()

        scaled_canvas = pygame.transform.scale(self.canvas, screen_size)

        self.screen.blit(scaled_canvas, (0, 0))
        pygame.display.flip()

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.render()

            self.clock.tick(FPS)

        pygame.quit()

import pygame

from menu import Menu
from world import World
from player import Player
from renderer import Renderer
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

        self.world = World()
        self.player = Player()
        self.renderer = Renderer()

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen

        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode(WINDOW_SIZE)

    def set_state(self, state):
        self.state = state

        gameplay = state == "gameplay"

        pygame.event.set_grab(gameplay)
        pygame.mouse.set_visible(not gameplay)
        pygame.mouse.get_rel()            

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue

            if self.state == "menu":
                action = self.menu.handle_event(event)

                if action == "PLAY":
                    self.set_state("gameplay")

                elif action == "EXIT":
                    self.running = False

            elif self.state == "gameplay":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.set_state("menu")

                elif event.type == pygame.MOUSEMOTION:
                    mouse_dx, mouse_dy = event.rel
                    self.player.rotate(mouse_dx, mouse_dy)

    def update(self, dt):
        if self.state == "gameplay":
            keys = pygame.key.get_pressed()

            self.player.update(dt, keys, self.world.is_solid,)        

    def render(self):
        self.canvas.fill(BACKGROUND_COLOR)

        if self.state == "menu":
            self.menu.render(self.canvas)

        elif self.state == "gameplay":
            self.renderer.render(
                self.canvas,
                self.player.position,
                self.player.angle,
                self.player.pitch,
                self.world.get_height,
                self.world.contains,
            )

        screen_size = self.screen.get_size()

        scaled_canvas = pygame.transform.scale(self.canvas, screen_size)

        self.screen.blit(scaled_canvas, (0, 0))
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000
            dt = min(dt, 0.05)

            self.handle_events()
            self.update(dt)
            self.render()

        pygame.quit()
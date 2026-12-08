
import pygame

from persistence import load_settings, save_settings
from settings import GameSettings, DisplaySettings, UISettings

from rendering.renderer import Renderer
from ui.cursor import load_cursor
from ui.menu import Menu
from ui.pause_menu import PauseMenu


class Game:
    def __init__(self):
        pygame.init()

        self.running = True

        self.settings = load_settings()

        self.fullscreen = self.settings.get("fullscreen", False)

        major, minor = DisplaySettings.OPENGL_VERSION

        pygame.display.gl_set_attribute(
            pygame.GL_CONTEXT_MAJOR_VERSION, major
        )

        pygame.display.gl_set_attribute(
            pygame.GL_CONTEXT_MINOR_VERSION, minor
        )

        pygame.display.gl_set_attribute(
            pygame.GL_CONTEXT_PROFILE_MASK,
            pygame.GL_CONTEXT_PROFILE_CORE,
        )

        self.window = pygame.Window(
            title = GameSettings.TITLE,
            size = DisplaySettings.WINDOW_SIZE,
            opengl = True,
            borderless = True, #BORDERLESS
            fullscreen_desktop = self.fullscreen,
        )

        load_cursor()

        self.canvas = pygame.Surface(
            DisplaySettings.INTERNAL_SIZE,
            pygame.SRCALPHA,
        )
        
        self.clock = pygame.time.Clock()

        self.state = "menu"
        self.menu = Menu()
        self.pause_menu = PauseMenu()

        self.world = None
        self.player = None
        self.renderer = Renderer()


    def load_gameplay(self):
        from entity.player import Player
        from world import World

        self.world = World()
        self.player = Player()

        self.renderer.initialize_gameplay()

        self.renderer.load_world(
            self.world.obstacles,
            self.world.width,
            self.world.height,
            self.world.fog,
            self.world.sky,
            self.world.lighting,
        )


    def start_game(self):
        if self.world is None:
            self.load_gameplay()

        self.set_state("gameplay")     


    def toggle_fullscreen(self):
        if self.fullscreen:
            self.window.set_windowed()
        else:
            self.window.set_fullscreen(desktop=True)

        self.fullscreen = not self.fullscreen

        self.settings["fullscreen"] = self.fullscreen

        save_settings(self.settings)


    def set_state(self, state):
        self.state = state

        gameplay = state == "gameplay"

        pygame.mouse.set_relative_mode(gameplay)


    def get_mouse_position(self, event):
        position = getattr(
            event, "pos", pygame.mouse.get_pos()
        )

        screen_size = self.window.size

        return self.renderer.display.get_canvas_position(
            position, screen_size
        )


    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue

            if self.state == "menu":
                mouse_position = self.get_mouse_position(event)

                action = self.menu.handle_event(
                    event, mouse_position
                )

                if action == "PLAY":
                    self.start_game()

                elif action == "EXIT":
                    self.running = False

            elif self.state == "gameplay":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.set_state("paused")

                    elif event.key == pygame.K_SPACE:
                        self.player.jump()                        

                elif event.type == pygame.MOUSEMOTION:
                    mouse_dx, mouse_dy = event.rel

                    self.player.rotate(mouse_dx, mouse_dy)

            elif self.state == "paused":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.set_state("gameplay")
                        continue

                mouse_position = self.get_mouse_position(event)

                action = self.pause_menu.handle_event(
                    event, mouse_position
                )

                if action == "RESUME GAME":
                    self.set_state("gameplay")

                elif action == "EXIT TO MAIN MENU":
                    self.set_state("menu")


    def update(self, dt):
        if self.state == "gameplay":
            keys = pygame.key.get_pressed()

            self.player.update(
                dt,
                keys,
                self.world.check_collision,
                self.world.get_support_height,
            )

            self.renderer.test_animation.update(dt)    


    def render_crosshair(self):
        width, height = DisplaySettings.INTERNAL_SIZE

        x = width // 2
        y = height // 2

        pygame.draw.line(
            self.canvas,
            UISettings.CROSSHAIR_COLOR,
            (x - 3, y),
            (x + 3, y),
        )

        pygame.draw.line(
            self.canvas,
            UISettings.CROSSHAIR_COLOR,
            (x, y - 3),
            (x, y + 3),
        ) 


    def render(self):
        show_world = self.state in ("gameplay", "paused")

        self.canvas.fill((0, 0, 0, 0))

        if self.state == "menu":
            self.canvas.fill(UISettings.BACKGROUND_COLOR)

            self.menu.render(self.canvas)

        elif self.state == "gameplay":
            camera_position = self.player.get_camera_position()

            self.renderer.render_world(
                camera_position,
                self.player.angle,
                self.player.pitch,
            )

            self.render_crosshair()

        elif self.state == "paused":
            self.pause_menu.render(self.canvas)

        window_size = self.window.size

        self.renderer.present(
            self.canvas, window_size, show_world
        )

        self.window.flip()


    def run(self):
        while self.running:
            dt = self.clock.tick(GameSettings.FPS) / 1000
            dt = min(dt, 0.05)

            self.handle_events()
            self.update(dt)
            self.render()

        pygame.quit()
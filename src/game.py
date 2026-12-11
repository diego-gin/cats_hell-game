
import pygame

from persistence import load_settings, save_settings
from settings import GameSettings, DisplaySettings, UISettings, MenuSettings, AudioSettings, LoadingSettings

from rendering.renderer import Renderer
from rendering.death_camera import DeathCamera
from audio.manager import AudioManager
from ui.cursor import load_cursor
from ui.loading_screen import LoadingScreen
from ui.menu import Menu
from ui.pause_menu import PauseMenu
from ui.death_menu import DeathMenu
from entity.combat import (get_melee_targets, get_closest_target, calculate_shot_direction, get_ranged_target,)


class Game:
    def __init__(self):
        pygame.mixer.pre_init(
            frequency=AudioSettings.FREQUENCY,
            size=AudioSettings.SAMPLE_SIZE,
            channels=AudioSettings.CHANNELS,
            buffer=AudioSettings.BUFFER_SIZE,
        )

        pygame.init()

        self.audio = AudioManager()

        self.running = True

        self.settings = load_settings()

        self.fullscreen = self.settings.get("fullscreen", False)

        self.window = self.create_window()

        load_cursor()

        self.canvas = pygame.Surface(DisplaySettings.INTERNAL_SIZE, pygame.SRCALPHA,)
        
        self.clock = pygame.time.Clock()
        self.state = "menu"

        self.menu = Menu(lambda effect: self.audio.play_sound("menu", effect))
        self.pause_menu = PauseMenu(lambda effect: self.audio.play_sound("menu", effect))

        self.loading_screen = LoadingScreen()

        self.loading_start_time = 0
        self.loading_rendered = False
        self.loading_complete = False

        self.world = None
        self.player = None

        self.renderer = Renderer()


    def create_window(self):
        major, minor = DisplaySettings.OPENGL_VERSION

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, major)

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, minor)

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK, pygame.GL_CONTEXT_PROFILE_CORE,)

        return pygame.Window(
            title=GameSettings.TITLE,
            size=DisplaySettings.WINDOW_SIZE,
            opengl=True,
            borderless=True,
            fullscreen_desktop=self.fullscreen,
        )


    def load_gameplay(self):
        from world import World

        self.world = World()

        self.renderer.initialize_gameplay()

        self.renderer.load_world(
            self.world.obstacles,
            self.world.width,
            self.world.height,
            self.world.fog,
            self.world.sky,
            self.world.lighting,
        )

        self.audio.preload_gameplay()
        self.initialize_session()


    def initialize_session(self):
        from entity.player import Player
        
        self.audio.stop_gameplay()
        self.audio.clear_emitters()

        self.player = Player()

        self.death_camera = None
        self.death_fade_time = 0.0
        self.death_interface_active = False
        self.death_menu = DeathMenu(lambda effect: self.audio.play_sound("menu", effect))

        self.renderer.load_character("cat")
        resources = self.renderer.character_resources["cat"]
        self.player.set_resources(resources)

        self.initialize_enemies()

        self.world.entities = [self.player, *self.enemies]

        self.update_audio_listener()


    def initialize_enemies(self):
        from entity.enemy import Enemy

        enemy_spawns = [
            ("woman", (2.5, 5.5, 0.0)),
            ("hazmat", (5.5, 4.5, 0.0)),
            ("elite", (7.5, 4.5, 0.0)),
            ("gman", (5.5, 7.0, 0.0)),
        ]

        self.enemies = []

        for name, position in enemy_spawns:
            self.renderer.load_character(name)

            resources = self.renderer.character_resources[name]
            enemy = Enemy(name, position, resources)

            self.enemies.append(enemy)

            self.audio.register_emitter(id(enemy), "enemy", name, enemy.get_position,)

        
    def start_game(self):
        if self.world is None:
            self.start_loading()
            return

        if self.player.dead:
            self.initialize_session()

        self.set_state("gameplay")


    def start_loading(self):
        self.loading_start_time = pygame.time.get_ticks()
        self.loading_rendered = False
        self.loading_complete = False

        self.set_state("loading")


    def restart_game(self):
        self.initialize_session()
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
        gameplay = state == "gameplay"

        self.audio.pause_gameplay(not gameplay)

        self.state = state

        pygame.mouse.set_relative_mode(gameplay)


    def get_mouse_position(self, event):
        if hasattr(event, "pos"):
            position = event.pos
        else:
            position = pygame.mouse.get_pos()

        screen_size = self.window.size

        return self.renderer.display.get_canvas_position(position, screen_size)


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
                self.handle_menu_event(event)

            elif self.state == "gameplay":
                if self.player.dead:
                    self.handle_death_event(event)
                else:
                    self.handle_gameplay_event(event)

            elif self.state == "paused":
                self.handle_pause_event(event)


    def handle_menu_event(self, event):
        mouse_position = self.get_mouse_position(event)
        action = self.menu.handle_event(event, mouse_position)

        if action == "PLAY":
            self.start_game()

        elif action == "EXIT":
            self.running = False


    def handle_gameplay_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            mouse_dx, mouse_dy = event.rel
            self.player.rotate(mouse_dx, mouse_dy)
            return

        if event.type != pygame.KEYDOWN:
            return

        if event.key == pygame.K_ESCAPE:
            self.set_state("paused")

        elif event.key == pygame.K_SPACE:
            self.player.jump()

        elif event.key == pygame.K_q:
            self.player.weapons.switch_weapon()

        elif event.key == pygame.K_r:
            self.player.weapons.start_reload()

        # Temporary debug controls
        elif event.key == pygame.K_5:
            self.player.take_damage(10)
            print("Health:", self.player.health)

        elif event.key == pygame.K_6:
            self.player.heal(10)
            print("Health:", self.player.health)

        elif event.key == pygame.K_7:
            self.player.weapons.collect_weapon("katana")

        elif event.key == pygame.K_8:
            self.player.weapons.collect_weapon("pistol")

        elif event.key == pygame.K_9:
            self.player.weapons.collect_weapon("machine_gun")


    def handle_pause_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.set_state("gameplay")
                return

        mouse_position = self.get_mouse_position(event)
        action = self.pause_menu.handle_event(event, mouse_position)

        if action == "RESUME GAME":
            self.set_state("gameplay")

        elif action == "EXIT TO MAIN MENU":
            self.set_state("menu")


    def handle_death_event(self, event):
        if not self.death_interface_active:
            return

        mouse_position = self.get_mouse_position(event)
        action = self.death_menu.handle_event(event, mouse_position)

        if action == "PLAY AGAIN":
            self.restart_game()

        elif action == "EXIT TO MAIN MENU":
            self.set_state("menu")


    def apply_melee_attack(self):
        weapons = self.player.weapons
        settings = weapons.get_equipped_settings()

        targets = get_melee_targets(
            self.player,
            self.enemies,
            settings["range"],
            settings["attack_angle"],
            self.world.has_line_of_sight,
        )

        if weapons.equipped_weapon == "claws":
            target = get_closest_target(self.player.position, targets)
            targets = [target] if target is not None else []

        for target in targets:
            target.take_damage(settings["damage"])


    def apply_ranged_attack(self):
        weapons = self.player.weapons
        settings = weapons.get_equipped_settings()

        origin = self.player.get_camera_position()

        direction = calculate_shot_direction(
            self.player.angle,
            self.player.pitch,
        )

        target = get_ranged_target(
            origin,
            direction,
            self.enemies,
            settings["range"],
            self.world.has_line_of_sight,
        )

        if target is not None:
            target.take_damage(settings["damage"])


    def update(self, dt):
        self.audio.update(dt)

        if self.state == "loading":
            self.update_loading()
            return

        if self.state != "gameplay":
            return

        self.update_player(dt)
        self.update_combat(dt)
        self.update_enemies(dt)
        self.update_death_camera(dt)
        self.update_audio()
        self.update_death_fade(dt)


    def update_loading(self):
        if not self.loading_rendered:
            return

        if not self.loading_complete:
            self.load_gameplay()
            self.loading_complete = True

        current_time = pygame.time.get_ticks()
        elapsed = (current_time - self.loading_start_time) / 1000.0

        if elapsed >= LoadingSettings.DURATION:
            self.set_state("gameplay")


    def update_player(self, dt):
        keys = pygame.key.get_pressed()

        self.player.update(
            dt,
            keys,
            self.world.check_collision,
            self.world.get_support_height,
        )


    def update_combat(self, dt):
        if self.player.dead:
            return

        weapons = self.player.weapons
        attack_pressed = pygame.mouse.get_pressed()[0]

        impact = weapons.update(dt, attack_pressed)

        if not impact:
            return

        settings = weapons.get_equipped_settings()
        attack_type = settings["attack_type"]

        if attack_type == "melee":
            self.apply_melee_attack()

        elif attack_type == "ranged":
            self.apply_ranged_attack()


    def update_enemies(self, dt):
        player_body_position = self.player.get_position()
        player_eye_position = self.player.get_camera_position()

        for enemy in self.enemies:
            enemy.update(
                dt,
                self.world.check_collision,
                self.world.get_support_height,
                player_body_position,
                self.player.height,
                player_eye_position,
                self.world.has_line_of_sight,
                self.player.take_damage,
                self.player.dead,
            )

            if enemy.dead:
                continue

            if enemy.behaviour.state in ("chase", "attack"):
                self.audio.notify_detection(id(enemy))


    def update_death_camera(self, dt):
        if not self.player.dead:
            return

        if self.death_camera is None:
            self.death_camera = DeathCamera(
                self.player.get_camera_position(),
                self.player.angle,
                self.player.pitch,
            )

        self.death_camera.update(
            dt,
            self.player.get_position(),
            self.world.has_line_of_sight,
        )


    def get_camera_data(self):
        if self.death_camera is not None:
            return (
                self.death_camera.position,
                self.death_camera.angle,
                self.death_camera.pitch,
            )

        return (
            self.player.get_camera_position(),
            self.player.angle,
            self.player.pitch,
        )


    def update_audio_listener(self):
        position, angle, _ = self.get_camera_data()

        self.audio.update_listener(position, angle)


    def update_audio(self):
        self.update_audio_listener()

        for enemy in self.enemies:
            if "death" in enemy.sound_events:
                self.audio.notify_death(id(enemy))

        self.audio.update_emitters()

        self.update_player_audio()
        self.update_weapon_audio()
        self.update_enemy_audio()


    def update_player_audio(self):
        for effect_name in self.player.sound_events:
            self.audio.play_sound("player", effect_name)

        self.player.sound_events.clear()


    def update_weapon_audio(self):
        weapons = self.player.weapons

        for weapon_name, effect_name in weapons.cancelled_sound_events:
            self.audio.stop_sound("weapons", effect_name, weapon_name)

        weapons.cancelled_sound_events.clear()

        for weapon_name, effect_name in weapons.sound_events:
            self.audio.play_sound("weapons", effect_name, weapon_name)

        weapons.sound_events.clear()


    def update_enemy_audio(self):
        for enemy in self.enemies:
            if not enemy.dead:
                emitter_id = id(enemy)

                for effect_name in enemy.sound_events:
                    self.audio.play_sound("emitter", effect_name, emitter_id)

            enemy.sound_events.clear()


    def update_death_fade(self, dt):
        if self.death_interface_active:
            return

        if self.death_camera is None:
            return

        if not self.death_camera.finished:
            return

        if not self.player.animation.finished:
            return

        self.death_fade_time = min(self.death_fade_time + dt, MenuSettings.Death.FADE_DURATION,)

        

        if self.death_fade_time >= MenuSettings.Death.FADE_DURATION:
            self.death_interface_active = True
            pygame.mouse.set_relative_mode(False)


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
            self.canvas.fill(MenuSettings.Main.BACKGROUND_COLOR)
            self.menu.render(self.canvas)

        elif self.state == "loading":
            self.loading_screen.render(self.canvas)

        elif self.state == "gameplay":
            self.render_gameplay()

        elif self.state == "paused":
            self.pause_menu.render(self.canvas)

        window_size = self.window.size

        self.renderer.present(self.canvas, window_size, show_world,)

        self.window.flip()

        if self.state == "loading":
            self.loading_rendered = True


    def render_gameplay(self):
        position, angle, pitch = self.get_camera_data()

        entities = self.enemies

        if self.death_camera is not None:
            entities = [*self.enemies, self.player]

        self.renderer.render_world(position, angle, pitch, entities,)

        if not self.player.dead:
            self.render_crosshair()
        else:
            self.death_menu.render(self.canvas, self.death_fade_time, self.death_interface_active,)


    def run(self):
        while self.running:
            dt = self.clock.tick(GameSettings.FPS) / 1000
            dt = min(dt, 0.05)

            self.handle_events()
            self.update(dt)
            self.render()

        pygame.quit()
from time import perf_counter
import pygame

import settings as cfg

from audio.manager import AudioManager

from cinematics.death_scene import DeathScene
from cinematics.win_scene import WinScene

from entity import combat

from map_loader import load_map_list

from menus.controls_menu import ControlsMenu
from menus.credits import Credits
from menus.main_menu import Menu
from menus.options_menu import OptionsMenu
from menus.pause_menu import PauseMenu

from persistence import load_settings, save_settings

from rendering.renderer import Renderer
from rendering.viewmodel import Viewmodel

from ui.cursor import load_cursor
from ui.debug_overlay import DebugOverlay
from ui.hud.effects import HUDEffects
from ui.hud.hud import HUD
from ui.loading_screen import LoadingScreen


class Game:
    def __init__(self):
        pygame.mixer.pre_init(
            frequency=cfg.AudioSettings.FREQUENCY,
            size=cfg.AudioSettings.SAMPLE_SIZE,
            channels=cfg.AudioSettings.CHANNELS,
            buffer=cfg.AudioSettings.BUFFER_SIZE,
        )

        pygame.init()

        self.audio = AudioManager()

        self.running = True

        self.settings = load_settings()

        cfg.AudioSettings.MASTER_VOLUME = self.settings["master_volume"]
        cfg.AudioSettings.MUSIC_VOLUME = self.settings["music_volume"]

        cfg.BloodSettings.ENABLED = self.settings["blood"]

        self.resolution = tuple(self.settings["resolution"])
        self.fullscreen = self.settings.get("fullscreen", False)

        self.window = self.create_window()

        load_cursor()

        self.canvas = pygame.Surface(
            cfg.DisplaySettings.INTERNAL_RESOLUTION,
            pygame.SRCALPHA,
        )

        self.viewmodel_canvas = pygame.Surface(
            cfg.DisplaySettings.VIEWMODEL_RESOLUTION, pygame.SRCALPHA
        )

        self.hud_canvas = pygame.Surface(
            cfg.DisplaySettings.HUD_RESOLUTION, pygame.SRCALPHA
        )

        self.clock = pygame.time.Clock()

        self.state = "menu"

        self.fade_in_time = 0.0

        self.menu = Menu(lambda effect: self.audio.play_sound("menu", effect))
        self.pause_menu = PauseMenu(
            lambda effect: self.audio.play_sound("menu", effect)
        )
        self.options_menu = OptionsMenu(
            lambda effect: self.audio.play_sound("menu", effect)
        )
        self.controls_menu = ControlsMenu(
            lambda effect: self.audio.play_sound("menu", effect)
        )

        self.credits = Credits()

        self.loading_screen = LoadingScreen()
        self.loading_start_time = 0
        self.loading_rendered = False
        self.loading_complete = False

        self.world = None
        self.player = None
        self.viewmodel = None
        self.hud = None
        self.hud_effects = None

        self.maps = load_map_list()
        self.map_id = self.maps[0]

        self.debug_mode = False

        self.debug_overlay = DebugOverlay()

        self.performance_visible = False
        self.debug_overlay_visible = False

        self.renderer = Renderer()

    def create_window(self):
        major, minor = cfg.DisplaySettings.OPENGL_VERSION

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION, major)

        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION, minor)

        pygame.display.gl_set_attribute(
            pygame.GL_CONTEXT_PROFILE_MASK,
            pygame.GL_CONTEXT_PROFILE_CORE,
        )

        return pygame.Window(
            title=cfg.GameSettings.TITLE,
            size=self.resolution,
            position=pygame.WINDOWPOS_CENTERED,
            opengl=True,
            borderless=True,
            fullscreen_desktop=self.fullscreen,
        )

    def load_gameplay(self):
        from map_loader import load_map
        from world import World

        map_data = load_map(self.map_id)

        if self.world is None:
            self.renderer.initialize_gameplay()
            self.audio.preload_gameplay()
            self.viewmodel = Viewmodel()
            self.hud = HUD()
            self.hud_effects = HUDEffects()

        self.world = World(map_data)

        self.renderer.load_world(
            self.world.objects,
            self.world.fog,
            self.world.sky,
            self.world.lighting,
            self.world.lights,
            self.world.light_beams,
        )

        self.initialize_session()

    def initialize_session(self):
        from entity.player import Player

        self.audio.stop_gameplay()
        self.audio.clear_emitters()
        self.renderer.blood.reset()

        player_spawn = next(
            obj for obj in self.world.objects if obj["type"] == "player_spawn"
        )

        self.player = Player(
            player_spawn["position"],
            player_spawn["angle"],
        )

        self.configure_weapon_audio()

        self.viewmodel.reset()

        self.hud.reset()
        self.hud_effects.reset()

        self.won = False

        self.death_scene = DeathScene(
            lambda effect: self.audio.play_sound("menu", effect)
        )

        self.win_scene = WinScene()

        self.renderer.load_character("cat")

        resources = self.renderer.character_resources["cat"]
        self.player.set_resources(resources)

        self.initialize_enemies()
        self.initialize_items()

        self.selected_enemy = None

        self.world.set_entities([self.player, *self.enemies])

        self.update_audio_listener()

    def configure_weapon_audio(self):
        weapons = self.player.weapons

        for weapon_name in ("pistol", "machine_gun"):
            duration = self.audio.get_sound_duration("weapons", "reload", weapon_name)

            weapons.set_reload_duration(weapon_name, duration)

    def initialize_enemies(self):
        from entity.enemy import Enemy

        self.enemies = []

        for obj in self.world.objects:
            if obj["type"] != "enemy":
                continue

            name = obj["enemy_type"]
            position = obj["position"]
            angle = obj["angle"]

            self.renderer.load_character(name)

            resources = self.renderer.character_resources[name]

            enemy = Enemy(name, position, resources, angle)

            self.enemies.append(enemy)

            self.audio.register_emitter(
                id(enemy),
                "enemy",
                name,
                enemy.get_position,
            )

    def initialize_items(self):
        from entity.items import Item, load_item_settings

        item_settings = load_item_settings()

        self.world.items = []

        for obj in self.world.objects:
            item_type = obj["type"]

            if item_type not in ("health", "armor", "weapon"):
                continue

            name = obj[f"{item_type}_type"]
            position = obj["position"]

            if name == "golden_katana":
                continue

            settings = item_settings[name]

            item = Item(name, position, settings)

            self.renderer.load_item(name)

            resources = self.renderer.item_resources[name]

            item.set_resources(resources)

            self.world.items.append(item)

    def can_resume_game(self):
        return (
            self.world is not None
            and self.player is not None
            and not self.player.dead
            and not self.won
        )

    def start_game(self, debug_mode=False):
        if debug_mode:
            map_id = cfg.DebugSettings.MAP

            if self.debug_overlay is None:
                self.debug_overlay = DebugOverlay()

            self.debug_overlay_visible = True
        else:
            map_id = self.maps[0]
            self.debug_overlay_visible = False

        if (
            self.world is None
            or self.world.id != map_id
            or self.debug_mode != debug_mode
        ):
            self.start_loading(map_id, debug_mode)
            return

        self.restart_game()

    def start_loading(self, map_id, debug_mode=False):
        self.map_id = map_id
        self.debug_mode = debug_mode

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

            self.window.size = self.resolution
            self.window.position = pygame.WINDOWPOS_CENTERED
        else:
            self.window.set_fullscreen(desktop=True)

        self.fullscreen = not self.fullscreen

        self.settings["fullscreen"] = self.fullscreen

        save_settings(self.settings)

    def set_resolution(self, resolution):
        self.resolution = tuple(resolution)

        if not self.fullscreen:
            self.window.size = self.resolution
            self.window.position = pygame.WINDOWPOS_CENTERED

        self.settings["resolution"] = list(resolution)

        save_settings(self.settings)

    def set_state(self, state):
        gameplay = state == "gameplay"

        self.audio.pause_gameplay(not gameplay)
        self.audio.set_music_paused(state == "paused")

        if gameplay and self.world is not None:
            self.audio.play_playlist()

        elif state in ("menu", "loading"):
            self.audio.stop_music(fade=True)

        if state == "gameplay" and self.state != "paused":
            self.fade_in_time = cfg.GameSettings.FADE_IN_DURATION

        if state == "menu":
            self.menu.configure(self.can_resume_game())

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

            if event.type == pygame.KEYDOWN and event.key == pygame.K_F11:
                self.toggle_fullscreen()
                continue

            if self.state == "menu":
                self.handle_menu_event(event)

            elif self.state == "options":
                self.handle_options_event(event)

            elif self.state == "controls":
                self.handle_controls_event(event)

            elif self.state == "credits":
                was_exiting = self.credits.exiting

                self.credits.handle_event(event)

                if self.credits.exiting and not was_exiting:
                    self.audio.stop_music(fade=True)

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

        if action == "RESUME GAME":
            if self.can_resume_game():
                self.set_state("gameplay")

        elif action == "NEW GAME":
            self.start_game()

        elif action == "OPTIONS":
            self.options_menu.reset()
            self.set_state("options")

        elif action == "CONTROLS":
            self.set_state("controls")

        elif action == "TEST ARENA" and cfg.DebugSettings.ENABLED:
            self.start_game(debug_mode=True)

        elif action == "CREDITS":
            self.start_credits()

        elif action == "EXIT":
            self.running = False

    def handle_options_event(self, event):
        mouse_position = self.get_mouse_position(event)

        action = self.options_menu.handle_event(
            event,
            mouse_position,
            self.settings,
        )

        if action is None:
            if event.type == pygame.MOUSEBUTTONUP:
                save_settings(self.settings)

            return

        key, value = action

        if key == "back":
            save_settings(self.settings)
            self.set_state("menu")
            return

        if key == "fullscreen":
            self.toggle_fullscreen()
            return

        if key == "resolution":
            self.set_resolution(value)
            return

        self.settings[key] = value

        if key in ("master_volume", "music_volume"):
            self.audio.set_volumes(
                self.settings["master_volume"],
                self.settings["music_volume"],
            )

        elif key == "blood":
            cfg.BloodSettings.ENABLED = value

            if self.world is not None:
                self.renderer.blood.set_enabled(value)

            save_settings(self.settings)

    def handle_controls_event(self, event):
        mouse_position = self.get_mouse_position(event)

        action = self.controls_menu.handle_event(
            event,
            mouse_position,
        )

        if action == "BACK":
            self.set_state("menu")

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

        elif event.key == pygame.K_F3:
            self.performance_visible = not self.performance_visible

        elif self.debug_mode:
            self.handle_debug_event(event.key)

    def handle_pause_event(self, event):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.set_state("gameplay")
            return

        mouse_position = self.get_mouse_position(event)
        action = self.pause_menu.handle_event(event, mouse_position)

        if action == "RESUME GAME":
            self.set_state("gameplay")

        elif action == "EXIT TO MAIN MENU":
            self.set_state("menu")

    def handle_debug_event(self, key):
        if key == pygame.K_F1:
            self.debug_overlay_visible = not self.debug_overlay_visible
            return
        if key == pygame.K_5:
            self.player.take_damage(10)
            print("Health:", self.player.health)
            return

        if key == pygame.K_6:
            self.player.heal(10)
            print("Health:", self.player.health)
            return

        weapon_keys = {
            pygame.K_7: "katana",
            pygame.K_8: "pistol",
            pygame.K_9: "machine_gun",
        }

        if key in weapon_keys:
            self.player.weapons.collect_weapon(weapon_keys[key])
            return

        enemy_keys = {
            pygame.K_1: "woman",
            pygame.K_2: "hazmat",
            pygame.K_3: "elite",
            pygame.K_4: "gman",
        }

        if key in enemy_keys:
            self.selected_enemy = enemy_keys[key]
            print("Selected enemy:", self.selected_enemy)
            return

        if key == pygame.K_F5:
            self.restart_game()
            return

        enemy = next(
            (enemy for enemy in self.enemies if enemy.name == self.selected_enemy),
            None,
        )

        if enemy is None:
            return

        if key == pygame.K_b:
            self.restore_enemy(enemy)
            return

        if enemy.dead:
            return

        if key == pygame.K_i:
            enemy.set_animation("idle")

        elif key == pygame.K_m:
            enemy.set_animation("move")

        elif key == pygame.K_t:
            enemy.set_animation("attack")

        elif key == pygame.K_k:
            enemy.take_damage(enemy.health)

    def restore_enemy(self, enemy):
        from entity.enemy import Enemy

        spawn = next(
            obj
            for obj in self.world.objects
            if obj["type"] == "enemy" and obj["enemy_type"] == enemy.name
        )

        restored = Enemy(
            enemy.name,
            spawn["position"],
            enemy.resources,
            spawn["angle"],
        )

        self.audio.remove_emitter(id(enemy))
        self.renderer.blood.pools.pop(enemy, None)

        if self.hud.boss_health.boss is enemy:
            self.hud.boss_health.reset()

        index = self.enemies.index(enemy)
        self.enemies[index] = restored

        self.world.set_entities([self.player, *self.enemies])

        self.audio.register_emitter(
            id(restored),
            "enemy",
            restored.name,
            restored.get_position,
        )

    def handle_death_event(self, event):
        mouse_position = self.get_mouse_position(event)

        action = self.death_scene.handle_event(
            event,
            mouse_position,
        )

        if action == "PLAY AGAIN":
            self.restart_game()

        elif action == "EXIT TO MAIN MENU":
            self.set_state("menu")

    def get_melee_attack_targets(self, settings):
        targets = combat.get_melee_targets(
            self.player,
            self.enemies,
            settings["range"],
            settings["attack_angle"],
            self.world.has_line_of_sight,
        )

        if self.player.weapons.equipped_weapon == "claws":
            target = combat.get_closest_target(self.player.position, targets)

            return [target] if target is not None else []

        return targets

    def get_ranged_attack_targets(self, settings):
        origin = self.player.get_camera_position()

        dispersion_angle = cfg.CombatSettings.RANGED_DISPERSION_ANGLE

        if self.player.aiming:
            dispersion_angle = cfg.CombatSettings.AIMED_DISPERSION_ANGLE

        direction = combat.calculate_shot_direction(
            self.player.angle,
            self.player.pitch,
            dispersion_angle,
        )

        hit = combat.get_ranged_target(
            origin,
            direction,
            self.enemies,
            settings["range"],
            self.world.has_line_of_sight,
        )

        return [hit] if hit is not None else []

    def update(self, dt):
        self.audio.update(dt)

        if self.state == "gameplay":
            self.fade_in_time = max(0.0, self.fade_in_time - dt)

        if self.state == "credits":
            self.update_credits(dt)
            return

        if self.state == "win":
            self.update_win(dt)
            return

        if self.state == "loading":
            self.update_loading()
            return

        if self.state != "gameplay":
            return

        previous_position = self.player.position.copy()

        self.update_player(dt)

        distance = self.player.position.distance_to(previous_position)

        self.viewmodel.update_bobbing(
            dt,
            distance,
            self.player.grounded and not self.player.dead,
            self.player.sprinting or self.player.sprint_decay > 0.0,
            self.player.get_step_distance(),
        )

        self.update_items(dt)

        weapons = self.player.weapons

        weapon_ready = (
            self.viewmodel.transition == "idle"
            and self.viewmodel.current_weapon == weapons.equipped_weapon
        )

        self.player.update_aim(
            dt,
            pygame.mouse.get_pressed()[2],
            weapon_ready,
        )

        self.viewmodel.muzzle_flash.update(dt)
        self.update_combat(dt)

        weapons = self.player.weapons

        self.viewmodel.update(dt, weapons.equipped_weapon, weapons.reloading)

        self.viewmodel.update_attack(
            weapons.equipped_weapon, weapons.attacking, weapons.get_attack_progress()
        )

        self.update_enemies(dt)
        self.hud.update(dt, self.player)

        self.hud_effects.update(
            dt,
            self.player.damage_directions,
            self.player.health,
        )

        self.player.damage_directions.clear()

        self.renderer.blood.update(
            dt,
            self.world.entities,
            self.player.health,
            self.world.get_surface_hit,
        )

        self.update_death(dt)
        self.update_audio()
        self.check_win()

    def update_loading(self):
        if not self.loading_rendered:
            return

        if not self.loading_complete:
            self.load_gameplay()
            self.loading_complete = True

        current_time = pygame.time.get_ticks()
        elapsed = (current_time - self.loading_start_time) / 1000.0

        if elapsed >= cfg.LoadingSettings.DURATION:
            self.set_state("gameplay")

    def update_player(self, dt):
        keys = pygame.key.get_pressed()

        self.player.update(
            dt,
            keys,
            self.world.check_collision,
            self.world.get_support_height,
            self.world.get_ceiling_height,
            self.world.has_vertical_clearance,
        )

        self.world.update_entity(self.player)

    def update_items(self, dt):
        for item in self.world.items:
            if item.collected:
                continue

            item.update(dt)

            collected = item.collect(self.player)

            if not collected:
                continue

            if item.type in ("health", "armor"):
                effect_name = f"{item.type}_pickup"

                self.audio.play_sound("items", effect_name)

    def update_combat(self, dt):
        if self.player.dead:
            return

        weapons = self.player.weapons
        attack_pressed = pygame.mouse.get_pressed()[0]

        aim_progress = self.player.aim_progress

        if 0.0 < aim_progress < 1.0:
            attack_pressed = False

        impact = weapons.update(dt, attack_pressed)

        if not impact:
            return

        settings = weapons.get_equipped_settings()
        attack_type = settings["attack_type"]

        if attack_type == "melee":
            targets = self.get_melee_attack_targets(settings)

            hits = []

            for target in targets:
                position = combat.get_melee_impact(
                    self.player,
                    target,
                )

                hits.append((target, position))

        elif attack_type == "ranged":
            self.viewmodel.trigger_recoil(weapons.equipped_weapon)

            hits = self.get_ranged_attack_targets(settings)

        else:
            return

        damage = settings["damage"]
        hit_confirmed = False

        for target, position in hits:
            if target.dead or damage <= 0:
                continue

            target.take_damage(damage)

            hit_confirmed = True

            self.hud.boss_health.register_hit(target)

            self.spawn_blood_hit(position)

        if hit_confirmed and weapons.equipped_weapon == "katana":
            weapons.sound_events.append(("katana", "impact"))

    def spawn_blood_hit(self, position):
        origin = pygame.Vector3(self.player.get_camera_position())

        impact = pygame.Vector3(position)

        direction = origin - impact

        if direction.length_squared() > 0:
            direction = direction.normalize()

        self.renderer.blood.spawn_hit(
            position,
            direction,
        )

    def update_enemies(self, dt):
        player_body_position = self.player.get_position()
        player_eye_position = self.player.get_camera_position()

        for enemy in self.enemies:
            if self.debug_mode:
                enemy.update_manual(
                    dt,
                    self.world.get_support_height,
                    self.world.get_ceiling_height,
                )

                self.world.update_entity(enemy)

                continue

            if not enemy.dead:
                distance = enemy.position.distance_to(self.player.position)

                if distance > cfg.EnemySettings.ACTIVATION_DISTANCE:
                    continue

            enemy.update(
                dt,
                self.world.check_collision,
                self.world.get_support_height,
                self.world.get_ceiling_height,
                player_body_position,
                self.player.height,
                player_eye_position,
                self.world.has_line_of_sight,
                self.player.take_damage,
                self.player.dead,
            )

            self.world.update_entity(enemy)

            if enemy.dead:
                continue

            if enemy.behaviour.state in ("chase", "attack"):
                self.audio.notify_detection(id(enemy))

    def check_win(self):
        if self.win_scene.can_start(self.player, self.enemies):
            self.start_win()

    def start_win(self):
        self.won = True

        self.win_scene.start(self.player, self.enemies)

        self.set_state("win")

        self.audio.stop_music(fade=True)

    def update_win(self, dt):
        self.win_scene.update(
            dt,
            self.player,
            self.enemies,
            self.world.has_line_of_sight,
            self.world.get_support_height,
            self.world.get_ceiling_height,
        )

        self.renderer.blood.update(
            dt,
            self.world.entities,
            self.player.health,
            self.world.get_surface_hit,
        )

        if self.win_scene.finished:
            self.start_credits()

    def start_credits(self):
        self.credits.start(self.canvas.get_height())
        self.set_state("credits")
        self.audio.play_credits_music()

    def update_credits(self, dt):
        was_exiting = self.credits.exiting

        self.credits.update(dt)

        if self.credits.exiting and not was_exiting:
            self.audio.stop_music(fade=True)

        if self.credits.finished:
            self.audio.stop_music()
            self.set_state("menu")

    def update_death(self, dt):
        if self.player.dead:
            self.death_scene.update(
                dt,
                self.player,
                self.world.has_line_of_sight,
            )

    def get_camera_data(self):
        if self.state == "win":
            return self.win_scene.get_camera_data()

        if self.player.dead and self.death_scene.camera is not None:
            return self.death_scene.get_camera_data()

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
        self.update_enemy_audio()

    def update_player_audio(self):
        for effect_name in self.player.sound_events:
            self.audio.play_sound("player", effect_name)

        self.player.sound_events.clear()

        weapons = self.player.weapons

        for weapon_name, effect_name in weapons.cancelled_sound_events:
            self.audio.stop_sound("weapons", effect_name, weapon_name)

        weapons.cancelled_sound_events.clear()

        for weapon_name, effect_name in weapons.sound_events:
            if effect_name == "pickup":
                if weapon_name == "katana":
                    pickup_effect = "katana_pickup"
                else:
                    pickup_effect = "weapon_pickup"

                self.audio.play_sound("items", pickup_effect)
            else:
                self.audio.play_sound("weapons", effect_name, weapon_name)

        weapons.sound_events.clear()

    def update_enemy_audio(self):
        for enemy in self.enemies:
            if not enemy.dead:
                emitter_id = id(enemy)

                for effect_name in enemy.sound_events:
                    self.audio.play_sound("emitter", effect_name, emitter_id)

            enemy.sound_events.clear()

    def render_crosshair(self):
        width, height = cfg.DisplaySettings.INTERNAL_RESOLUTION

        x = width // 2
        y = height // 2

        pygame.draw.line(
            self.canvas,
            cfg.UISettings.CROSSHAIR_COLOR,
            (x - 3, y),
            (x + 3, y),
        )

        pygame.draw.line(
            self.canvas,
            cfg.UISettings.CROSSHAIR_COLOR,
            (x, y - 3),
            (x, y + 3),
        )

    def render(self):
        show_world = self.state in ("gameplay", "paused", "win")

        self.canvas.fill((0, 0, 0, 0))
        self.viewmodel_canvas.fill((0, 0, 0, 0))
        self.hud_canvas.fill((0, 0, 0, 0))

        if self.state == "menu":
            self.canvas.fill(cfg.MenuSettings.Main.BACKGROUND_COLOR)
            self.menu.render(self.canvas)

        elif self.state == "options":
            self.options_menu.render(
                self.canvas,
                self.settings,
            )

        elif self.state == "controls":
            self.controls_menu.render(self.canvas)

        elif self.state == "credits":
            self.credits.render(self.canvas)

        elif self.state == "loading":
            self.loading_screen.render(self.canvas)

        elif self.state == "gameplay":
            self.render_gameplay()

        elif self.state == "win":
            self.render_win()

        elif self.state == "paused":
            self.pause_menu.render(self.canvas)

        window_size = self.window.size

        aim_progress = 0.0

        if show_world and self.player is not None:
            if not self.player.dead:
                aim_progress = self.player.aim_progress

        muzzle_flash_canvas = None

        if self.state == "gameplay" and not self.player.dead:
            muzzle_flash_canvas = self.viewmodel.muzzle_flash_canvas

        if self.state == "gameplay":
            self.render_fade_in()

        self.renderer.display.present(
            self.canvas,
            window_size,
            show_world,
            self.viewmodel_canvas,
            self.hud_canvas,
            aim_progress,
            muzzle_flash_canvas,
        )

        self.window.flip()

        if self.state == "loading":
            self.loading_rendered = True

    def update_flash_lighting(self):
        flash = self.viewmodel.muzzle_flash

        intensity = flash.get_intensity()
        muzzle_position = self.viewmodel.muzzle_position

        position = self.player.get_camera_position()

        if self.player.dead or muzzle_position is None:
            intensity = 0.0

        if intensity > 0.0:
            light_position = self.renderer.screen_to_world(
                muzzle_position,
                cfg.MuzzleFlashSettings.LIGHT_DEPTH,
                position,
                self.player.angle,
                self.player.pitch,
            )

            if self.world.has_line_of_sight(position, light_position):
                position = light_position

        self.renderer.configure_flash_light(position, intensity)

    def render_win(self):
        position, angle, pitch = self.get_camera_data()

        self.renderer.update_projection(0.0)

        self.renderer.configure_flash_light(
            position,
            0.0,
        )

        self.renderer.render_world(
            position,
            angle,
            pitch,
            self.world.entities,
            self.world.items,
        )

        self.win_scene.render(self.canvas)

    def render_fade_in(self):
        if self.fade_in_time <= 0.0:
            return

        duration = cfg.GameSettings.FADE_IN_DURATION
        opacity = self.fade_in_time / duration
        alpha = int(255 * opacity)

        self.canvas.fill((0, 0, 0, alpha))

    def render_gameplay(self):
        position, angle, pitch = self.get_camera_data()

        entities = self.enemies

        if self.player.dead:
            entities = self.world.entities

        aim_progress = self.player.aim_progress

        if self.player.dead:
            aim_progress = 0.0

        self.renderer.update_projection(aim_progress)

        if not self.player.dead:
            self.viewmodel.render(
                self.viewmodel_canvas,
                aim_progress,
            )

        self.update_flash_lighting()

        self.renderer.render_world(
            position,
            angle,
            pitch,
            entities,
            self.world.items,
        )

        if not self.player.dead:
            self.renderer.blood.render_overlay(self.canvas)

            self.hud_effects.render(self.canvas)
            self.hud.render(self.hud_canvas, self.player)

            if not self.player.aiming:
                self.render_crosshair()

            if self.debug_mode and self.debug_overlay_visible:
                self.debug_overlay.render(self.canvas, self.selected_enemy)
        else:
            self.death_scene.render(self.canvas)

        if self.performance_visible:
            self.debug_overlay.render_performance(self.canvas)

    def run(self):
        while self.running:
            frame_time = self.clock.tick(cfg.GameSettings.FPS) / 1000
            dt = min(frame_time, 0.05)

            self.handle_events()

            if self.performance_visible and self.state == "gameplay":
                start = perf_counter()

                self.update(dt)

                update_time = perf_counter() - start

                start = perf_counter()

                self.render()

                render_time = perf_counter() - start

                if self.state == "gameplay":
                    self.debug_overlay.update_performance(
                        frame_time,
                        update_time,
                        render_time,
                        len(self.enemies),
                        len(self.renderer.blood.particles.particles),
                    )
            else:
                self.update(dt)
                self.render()

        pygame.quit()

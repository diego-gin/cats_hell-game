import math

import pygame

from settings import ROOT_DIR
import settings as cfg

from effects.muzzle_flash import MuzzleFlash


class Viewmodel:
    def __init__(self):
        self.sprites = {}
        self.aim_sprites = {}
        self.attack_frames = {}

        self.load_sprites()

        self.muzzle_flash = MuzzleFlash()

        self.muzzle_flash_canvas = pygame.Surface(
            cfg.DisplaySettings.VIEWMODEL_RESOLUTION,
            pygame.SRCALPHA,
        )

        self.reset()

    def reset(self):
        self.current_weapon = "claws"
        self.transition = "idle"
        self.visibility = 1.0

        self.bob_phase = 0.0
        self.bob_x = 0.0
        self.bob_y = 0.0

        self.recoil = 0.0
        self.recoil_recovery = 0.0

        self.attack_progress = None

        self.muzzle_flash.reset()

        self.muzzle_position = None
        self.muzzle_flash_canvas.fill((0, 0, 0, 0))

    def load_sprites(self):
        root = ROOT_DIR
        directory = root / "assets" / "sprites" / "viewmodel"

        canvas_width, canvas_height = cfg.DisplaySettings.VIEWMODEL_RESOLUTION

        width = round(canvas_width * cfg.ViewmodelSettings.SIZE)
        height = round(canvas_height * cfg.ViewmodelSettings.SIZE)

        size = (width, height)

        weapon_names = (
            "claws",
            "katana",
            "pistol",
            "machine_gun",
        )

        for name in weapon_names:
            weapon_directory = directory / name
            idle_path = weapon_directory / "idle.png"

            if idle_path.is_file():
                self.sprites[name] = self.load_sprite(idle_path, size)

            aim_path = weapon_directory / "aim.png"

            if aim_path.is_file():
                self.aim_sprites[name] = self.load_sprite(aim_path, size)

            sheet_settings = cfg.ViewmodelSettings.ATTACK_SPRITESHEETS.get(name)
            sheet_path = weapon_directory / "attack.png"

            if sheet_settings is not None and sheet_path.is_file():
                self.attack_frames[name] = self.load_spritesheet(
                    sheet_path,
                    size,
                    sheet_settings,
                )

                continue

            attack_directory = weapon_directory / "attack"

            if not attack_directory.is_dir():
                continue

            frames = []

            for path in sorted(attack_directory.glob("*.png")):
                frame = self.load_sprite(path, size)
                frames.append(frame)

            self.attack_frames[name] = frames

    def load_sprite(self, path, size):
        sprite = pygame.image.load(str(path))

        return pygame.transform.scale(sprite, size)

    def load_spritesheet(self, path, size, settings):
        sheet = pygame.image.load(str(path))

        columns = settings["columns"]
        rows = settings["rows"]
        frame_count = settings["frames"]

        frame_width = sheet.get_width() // columns
        frame_height = sheet.get_height() // rows

        frames = []

        for index in range(frame_count):
            column = index % columns
            row = index // columns

            x = column * frame_width
            y = row * frame_height

            rect = pygame.Rect(
                x,
                y,
                frame_width,
                frame_height,
            )

            frame = sheet.subsurface(rect)
            frame = pygame.transform.scale(frame, size)

            frames.append(frame)

        return frames

    def trigger_recoil(self, weapon_name):
        if weapon_name != self.current_weapon:
            return

        if self.transition != "idle":
            return

        if weapon_name in cfg.MuzzleFlashSettings.POSITIONS:
            self.muzzle_flash.trigger(weapon_name)

        if weapon_name == "pistol":
            self.recoil = cfg.ViewmodelSettings.PISTOL_RECOIL
            self.recoil_recovery = cfg.ViewmodelSettings.PISTOL_RECOIL_RECOVERY

        elif weapon_name == "machine_gun":
            self.recoil = cfg.ViewmodelSettings.MACHINE_GUN_RECOIL
            self.recoil_recovery = cfg.ViewmodelSettings.MACHINE_GUN_RECOIL_RECOVERY

    def update_recoil(self, dt):
        factor = math.exp(-self.recoil_recovery * dt)

        self.recoil *= factor

        if self.recoil < 0.001:
            self.recoil = 0.0

    def update_bobbing(self, dt, distance, grounded, sprinting, step_length):
        target_x = 0.0
        target_y = 0.0

        if grounded and distance > 0.0001:
            step_progress = distance / step_length

            self.bob_phase += step_progress * math.pi
            self.bob_phase %= math.tau

            amplitude_x = cfg.ViewmodelSettings.BOB_AMPLITUDE_X
            amplitude_y = cfg.ViewmodelSettings.BOB_AMPLITUDE_Y

            if sprinting:
                multiplier = cfg.ViewmodelSettings.BOB_SPRINT_MULTIPLIER

                amplitude_x *= multiplier
                amplitude_y *= multiplier

            target_x = math.sin(self.bob_phase) * amplitude_x
            target_y = abs(math.sin(self.bob_phase)) * amplitude_y

        smoothing = cfg.ViewmodelSettings.BOB_SMOOTHING
        factor = 1.0 - math.exp(-smoothing * dt)

        self.bob_x += (target_x - self.bob_x) * factor
        self.bob_y += (target_y - self.bob_y) * factor

    def update_attack(self, weapon_name, attacking, progress):
        self.attack_progress = None

        if weapon_name != self.current_weapon:
            return

        if self.transition != "idle":
            return

        if attacking:
            self.attack_progress = progress

    def update(self, dt, weapon_name, reloading):
        self.update_recoil(dt)

        weapon_changed = weapon_name != self.current_weapon

        if weapon_changed:
            self.transition = "exit"
            self.recoil = 0.0

        elif reloading:
            self.transition = "reload"
            self.recoil = 0.0

        elif self.transition in ("reload", "exit"):
            self.transition = "enter"

        if self.transition in ("exit", "reload"):
            speed = dt / cfg.ViewmodelSettings.EXIT_DURATION

            self.visibility = max(0.0, self.visibility - speed)

            if self.visibility == 0.0 and weapon_changed:
                self.current_weapon = weapon_name

                if reloading:
                    self.transition = "reload"
                else:
                    self.transition = "enter"

        elif self.transition == "enter":
            speed = dt / cfg.ViewmodelSettings.ENTER_DURATION

            self.visibility = min(1.0, self.visibility + speed)

            if self.visibility == 1.0:
                self.transition = "idle"

    def get_current_sprite(self, aim_progress=0.0):
        frames = self.attack_frames.get(self.current_weapon)

        if frames and self.attack_progress is not None:
            frame_count = len(frames)

            index = int(self.attack_progress * frame_count)
            index = min(index, frame_count - 1)

            return frames[index]

        if aim_progress >= cfg.ADSSettings.SPRITE_SWITCH_POINT:
            sprite = self.aim_sprites.get(self.current_weapon)

            if sprite is not None:
                return sprite

        return self.sprites.get(self.current_weapon)

    def render(self, canvas, aim_progress=0.0):
        self.muzzle_position = None
        self.muzzle_flash_canvas.fill((0, 0, 0, 0))

        if self.visibility == 0.0:
            return

        sprite = self.get_current_sprite(aim_progress)

        if sprite is None:
            return

        canvas_width, canvas_height = canvas.get_size()
        sprite_width, sprite_height = sprite.get_size()

        switch_point = cfg.ADSSettings.SPRITE_SWITCH_POINT

        aimed = aim_progress >= switch_point and self.current_weapon in self.aim_sprites

        x = (canvas_width - sprite_width) / 2
        x += cfg.ViewmodelSettings.OFFSET_X

        y = canvas_height - sprite_height

        if aimed:
            offset_x, offset_y = cfg.ADSSettings.OFFSETS.get(
                self.current_weapon, (0, 0)
            )

            x += offset_x
            y += offset_y

        elif self.current_weapon in self.aim_sprites:
            entry_progress = min(1.0, aim_progress / switch_point)

            offset_x, offset_y = cfg.ADSSettings.ENTRY_OFFSET

            x += offset_x * entry_progress
            y += offset_y * entry_progress

        zoom = 1.0 + (cfg.ADSSettings.SCALE - 1.0) * aim_progress

        recoil_multiplier = (
            1.0 - (1.0 - cfg.ADSSettings.RECOIL_MULTIPLIER) * aim_progress
        )

        recoil = self.recoil * recoil_multiplier
        scale = zoom * (1.0 + recoil)

        pivot_x = canvas_width / 2
        pivot_y = canvas_height * (1.0 - aim_progress * 0.5)

        x = pivot_x + (x - pivot_x) * scale
        y = pivot_y + (y - pivot_y) * scale

        if scale != 1.0:
            sprite = pygame.transform.scale_by(sprite, scale)

        if aim_progress > 0.0:
            minimum_bottom = canvas_height - sprite.get_height()
            y = max(y, minimum_bottom)

        progress = math.sin(self.visibility * math.pi / 2)
        transition_offset = sprite.get_height() * (1.0 - progress)

        y += transition_offset

        bob_multiplier = 1.0 - aim_progress

        x += self.bob_x * bob_multiplier
        y += self.bob_y * bob_multiplier

        canvas.blit(sprite, (round(x), round(y)))

        self.render_muzzle_flash(x, y, scale, aimed)

    def render_muzzle_flash(self, x, y, scale, aimed):
        if self.transition != "idle":
            return

        if self.muzzle_flash.weapon_name != self.current_weapon:
            return

        positions = cfg.MuzzleFlashSettings.POSITIONS.get(self.current_weapon)

        if positions is None:
            return

        mode = "aim" if aimed else "idle"

        muzzle_x, muzzle_y = positions[mode]

        position_x = round(x) + muzzle_x * scale
        position_y = round(y) + muzzle_y * scale

        self.muzzle_position = (position_x, position_y)

        self.muzzle_flash.render(
            self.muzzle_flash_canvas,
            self.muzzle_position,
            scale,
        )

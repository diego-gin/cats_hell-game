import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT_DIR = Path(sys._MEIPASS)
else:
    ROOT_DIR = Path(__file__).resolve().parent.parent


# CORE

class GameSettings:
    TITLE = "cat's hell"
    FPS = 60
    FADE_IN_DURATION = 0.6


class DisplaySettings:
    OPENGL_VERSION = (3, 3)
    INTERNAL_RESOLUTION = (640, 360)
    RESOLUTIONS = (
        (1280, 720),
        (1920, 1080),
    )
    VIEWMODEL_RESOLUTION = (640, 360)
    SPRITE_RESOLUTION = (1280, 720)
    UI_RESOLUTION = (1280, 720)
    HUD_RESOLUTION = (1280, 720)  # (960, 540)
    

class BloomSettings:
    ENABLED = True
    RESOLUTION_SCALE = 0.5
    THRESHOLD = 0.0
    INTENSITY = 1.2
    RADIUS = 3.0
    PEAK_PRESERVATION = 0.35
    EMISSION_FOG_POWER = 1.0


class VolumetricSettings:
    ENABLED = True
    OPACITY = 0.10
    SOFT_INTERSECTION = 0.35
    SCATTERING_STRENGTH = 1.5
    FOG_POWER = 1.0


# GAMEPLAY

class PhysicsSettings:
    GRAVITY = 9.8
    COLLISION_ITERATIONS = 6
    COLLISION_EPSILON = 0.0001
    GRID_CELL_SIZE = 4.0
    ENTITY_GRID_CELL_SIZE = 2.0

    # Movement
    STEP_HEIGHT = 0.25
    MAX_SLOPE_ANGLE = 45.0
    GROUND_SNAP_DISTANCE = 0.25


class PlayerSettings:
    HEIGHT = 0.90

    # Audio
    IDLE_SOUND_INTERVAL = (15.0, 40.0)
    HIT_SOUND_INTERVAL = (2, 3)

    # Movement
    SPEED = 2.0
    RADIUS = 0.2
    STEP_DISTANCE = 0.9
    SPRINT_STEP_DISTANCE = 1.6

    # Camera
    CAMERA_HEIGHT = 0.75
    STEP_CAMERA_SMOOTHING = 15.0
    MAX_PITCH = 85.0
    MOUSE_SENSITIVITY = 0.003
    MOUSE_SENSITIVITY_Y = 0.12

    # Jump
    JUMP_SPEED = 3.5

    # Crouch
    CROUCH_HEIGHT = 0.40
    CROUCH_SPEED = 1.5
    CROUCH_TRANSITION_SPEED = 2.0

    # Sprint
    MAX_STAMINA = 1.0
    SPRINT_SPEED = 5.0
    SPRINT_DURATION = 2.0
    SPRINT_DECAY_DURATION = 1.0
    STAMINA_RECOVERY_TIME = 3.0

    # Combat
    MAX_HEALTH = 100
    MAX_ARMOR = 100


class EnemySettings:
    SCALE = 0.6

    FIELD_OF_VIEW = 90.0
    EYE_HEIGHT_RATIO = 0.9
    DETECTION_RADIUS = 7.0
    CHASE_RADIUS = 15.0
    ACTIVATION_DISTANCE = 25.0

    MELEE_ATTACK_RADIUS = 0.8
    MELEE_ATTACK_ANGLE = 90.0
    RANGED_ATTACK_RADIUS = 5.0

    AI_UPDATE_INTERVAL = 0.1
    IDLE_DURATION = (2.0, 4.0)
    WANDER_DURATION = (0.5, 2.0)
    IDLE_SOUND_INTERVAL = (2.0, 5.0)

    NAVIGATION_DISTANCE = 0.4
    NAVIGATION_INTERVAL = 0.4
    NAVIGATION_ANGLES = (30, -30, 60, -60, 90, -90, 120, -120)


class CombatSettings:
    RANGED_DISPERSION_ANGLE = 3.5
    AIMED_DISPERSION_ANGLE = 2.0
    HEADSHOT_HEIGHT_RATIO = 0.80
    HEADSHOT_DAMAGE_MULTIPLIER = 1.15


class ItemSettings:
    PICKUP_RADIUS = 0.35
    SCALE = 0.5
    MIN_LIGHT = 0.65


# RENDERING

class RenderSettings:
    # Projection
    FOV = 90
    NEAR_PLANE = 0.05
    FAR_PLANE = 32.0
    BATCH_CELL_SIZE = 8.0

    FRONT_TO_BACK = True
    OCCLUSION_CULLING = False

    OCCLUSION_MAX_QUERIES = 16
    OCCLUSION_MIN_DISTANCE = 4.0
    OCCLUSION_BOUNDS_PADDING = 0.01
    MAX_LOCAL_LIGHTS = 8
    LIGHT_GRID_CELL_SIZE = 4.0

    # Shadow
    SHADOW_RADIUS = 0.25
    SHADOW_OPACITY = 0.55
    SHADOW_SOFTNESS = 0.5
    SHADOW_OFFSET = 0.002


class AnimationSettings:
    FPS = 12


class ViewmodelSettings:
    SIZE = 1.0
    OFFSET_X = 0
    LIGHT_DEPTH = 0.35

    ENTER_DURATION = 0.25
    EXIT_DURATION = 0.20

    # Bobbing
    BOB_AMPLITUDE_X = 5.0
    BOB_AMPLITUDE_Y = 4.0
    BOB_SPRINT_MULTIPLIER = 1.3
    BOB_SMOOTHING = 10.0

    # Recoil
    PISTOL_RECOIL = 0.08
    PISTOL_RECOIL_RECOVERY = 14.0

    MACHINE_GUN_RECOIL = 0.04
    MACHINE_GUN_RECOIL_RECOVERY = 22.0

    ATTACK_SPRITESHEETS = {
        "katana": {
            "columns": 5,
            "rows": 7,
            "frames": 31,
        },
        "claws": {
            "columns": 4,
            "rows": 3,
            "frames": 12,
        },
    }


class ADSSettings:
    # Positioning
    OFFSETS = {
        "pistol": (1, -1),
        "machine_gun": (1, -1),
    }

    ENTRY_OFFSET = (-60, -35)

    # Transition
    SPRITE_SWITCH_POINT = 0.5
    TRANSITION_DURATION = 0.25

    # Zoom
    FOV_MULTIPLIER = 0.85
    SCALE = 1.25

    # Multipliers
    SENSITIVITY_MULTIPLIER = 0.75
    RECOIL_MULTIPLIER = 0.5

    # Peripheral blur
    BLUR_STRENGTH = 1.5
    BLUR_START = 0.45
    BLUR_END = 1.0


# VFX

class MuzzleFlashSettings:
    DURATION = 0.05
    SIZE = 100
    OPACITY = 0.90

    # Elite muzzle flash
    ELITE_DURATION = 0.07
    ELITE_SIZE = 0.20

    SCALE_RANGE = (0.85, 1.15)
    ROTATION_RANGE = (-30, 30)

    POSITIONS = {
        "pistol": {
            "idle": (383, 222),
            "aim": (317, 190),
        },
        "machine_gun": {
            "idle": (407, 240),
            "aim": (317, 195),
        },
    }

    # Dynamic light
    LIGHT_COLOR = (1.0, 0.75, 0.4)
    LIGHT_RADIUS = 2.0
    LIGHT_INTENSITY = 1.2
    LIGHT_DEPTH = 0.35
    VIEWMODEL_LIGHT_INTENSITY = 0.6


class BloodSettings:
    ENABLED = True

    # Pools
    POOL_RADIUS = 0.5
    POOL_GROWTH_TIME = 2.0

    # Splatter
    SPLATTER_DURATION = 0.25
    SPLATTER_SIZE = (0.55, 0.85)
    SPLATTER_START_SCALE = 0.25

    # Particles
    PARTICLE_VARIATIONS = 16
    PARTICLE_COUNT = (12, 18)
    PARTICLE_SIZE = (0.015, 0.045)
    PARTICLE_SPEED = (1.0, 3.0)
    PARTICLE_LIFETIME = 8.0
    PARTICLE_FADE_DURATION = 1.0
    PARTICLE_MAX_AIR_TIME = 3.0
    PARTICLE_LIMIT = 500

    # Overlay
    OVERLAY_PATH = "assets/sprites/effects/blood/overlay.png"
    OVERLAY_OPACITY = 200
    OVERLAY_THRESHOLD = 30
    OVERLAY_FADE_IN_DURATION = 0.25
    OVERLAY_FADE_OUT_DURATION = 0.8


# AUDIO

class AudioSettings:
    FREQUENCY = 44100
    SAMPLE_SIZE = -16
    CHANNELS = 2
    BUFFER_SIZE = 512

    # Mixer channels
    MIXER_CHANNELS = 32
    MENU_CHANNELS = 4
    ENEMY_SLOTS = 4
    CHANNELS_PER_ENEMY = 4

    # Volume
    MASTER_VOLUME = 1.0
    MUSIC_VOLUME = 0.6
    SFX_VOLUME = 1.0
    WEAPON_VOLUME = 1.0

    # Music
    MUSIC_FADE_OUT = 1000
    MUSIC_TRANSITION_DURATION = 3.0

    MUSIC_PAUSE_VOLUME = 0.6
    MUSIC_PAUSE_TRANSITION = 0.4

    # Spatial audio
    SOUND_RANGE = 6.0
    SOUND_ACTIVATION_RANGE = 7.0

    # Enemies
    HIT_SOUND_COOLDOWN = 0.3


# INTERFACE

class ThemeSettings:
    BACKGROUND_COLOR = (20, 20, 20)
    TITLE_COLOR = (180, 20, 20)
    TEXT_COLOR = (220, 220, 220)
    ACCENT_COLOR = (255, 190, 80)


class UISettings:
    CROSSHAIR_COLOR = (255, 255, 255)

    # Cursor
    CURSOR_PATH = "assets/ui/cursor.png"
    CURSOR_SIZE = (36, 36)
    CURSOR_HOTSPOT = (0, 0)


class MenuSettings:
    class Main:
        # Styling
        BACKGROUND_COLOR = ThemeSettings.BACKGROUND_COLOR

        TITLE_FONT_SIZE = 36
        TITLE_COLOR = ThemeSettings.TITLE_COLOR

        BUTTON_SIZE = 18
        BUTTON_COLOR = ThemeSettings.TEXT_COLOR
        BUTTON_HOVER_COLOR = ThemeSettings.ACCENT_COLOR

        # Parameters
        TITLE_POSITION_Y = 0.20
        FOOTER_POSITION_Y = 0.90
        CONTENT_SPACING = 30
        CONTENT_OFFSET_Y = 0

    class Options:
        # Styling
        BACKGROUND_COLOR = ThemeSettings.BACKGROUND_COLOR

        TITLE_FONT_SIZE = 36
        TITLE_COLOR = ThemeSettings.TEXT_COLOR

        FONT_SIZE = 20
        LABEL_COLOR = ThemeSettings.TEXT_COLOR
        ACTIVE_COLOR = ThemeSettings.ACCENT_COLOR

        BUTTON_SIZE = 18
        BUTTON_COLOR = ThemeSettings.TEXT_COLOR
        BUTTON_HOVER_COLOR = ThemeSettings.ACCENT_COLOR

        # Parameters
        TITLE_POSITION_Y = 0.20
        FOOTER_POSITION_Y = 0.90
        CONTENT_SPACING = 30
        CONTENT_OFFSET_Y = 0

        CONTENT_WIDTH = 400
        CONTROL_OFFSET_X = 170

        SLIDER_SIZE = (150, 6)
        SLIDER_HITBOX_PADDING = 18
        PERCENTAGE_GAP = 12

        RESOLUTION_SIZE = (120, 26)
        CONTROL_GAP = 10

        CHECKBOX_SIZE = 14
        CHECKBOX_INSET = 2
        FULLSCREEN_LABEL_GAP = 6
        FULLSCREEN_HITBOX_EXTRA = 100

        BLOOD_SIZE = (70, 26)

    class Controls:
        # Styling
        BACKGROUND_COLOR = ThemeSettings.BACKGROUND_COLOR

        TITLE_FONT_SIZE = 36
        TITLE_COLOR = ThemeSettings.TEXT_COLOR

        FONT_SIZE = 18
        LABEL_COLOR = ThemeSettings.TEXT_COLOR
        ACTIVE_COLOR = ThemeSettings.ACCENT_COLOR

        BUTTON_SIZE = 18
        BUTTON_COLOR = ThemeSettings.TEXT_COLOR
        BUTTON_HOVER_COLOR = ThemeSettings.ACCENT_COLOR

        # Parameters
        TITLE_POSITION_Y = 0.20
        FOOTER_POSITION_Y = 0.90
        CONTENT_SPACING = 30
        CONTENT_OFFSET_Y = 0

        CONTENT_WIDTH = 540
        COLUMN_GAP = 20
        KEY_OFFSET_X = 140

    class Pause:
        # Styling
        TITLE_FONT_SIZE = 28
        TITLE_COLOR = ThemeSettings.TEXT_COLOR

        BUTTON_SIZE = 18
        BUTTON_COLOR = ThemeSettings.TEXT_COLOR
        BUTTON_HOVER_COLOR = ThemeSettings.ACCENT_COLOR

        OVERLAY_COLOR = (0, 0, 0, 150)
        PANEL_COLOR = ThemeSettings.BACKGROUND_COLOR
        BORDER_COLOR = (40, 40, 40)

        # Parameters
        TITLE_POSITION_Y = 0.39
        FOOTER_POSITION_Y = 0.64
        CONTENT_SPACING = 30
        CONTENT_OFFSET_Y = 15

        PANEL_SIZE = (280, 160)

    class Death:
        # Styling
        TITLE_FONT_SIZE = 48
        TITLE_COLOR = ThemeSettings.TITLE_COLOR

        BUTTON_SIZE = 18
        BUTTON_COLOR = (210, 210, 210)
        BUTTON_HOVER_COLOR = (255, 255, 255)

        # Parameters
        TITLE_POSITION_Y = 0.30
        FOOTER_POSITION_Y = 0.79
        CONTENT_SPACING = 30
        CONTENT_OFFSET_Y = 56

        FADE_DURATION = 0.8
        FADE_OPACITY = 0.25


class HUDSettings:
    REFERENCE_SIZE = (640, 360)

    # Appearance
    COLOR = (255, 176, 0)
    OPACITY = 255
    STAMINA_BACKGROUND_COLOR = (60, 45, 0)

    # Font
    FONT_PATH = None
    FONT_SIZE = 28

    # Positioning
    HEALTH_POSITION = (16, 320)
    ARMOR_POSITION = (116, 320)
    STAMINA_POSITION = (280, 330)
    WEAPON_POSITION = (624, 318)

    # Dimensions
    ICON_SIZE = (24, 24)
    WEAPON_ICON_SIZE = (28, 28)
    SPRINT_ICON_SIZE = (16, 16)
    STAMINA_SIZE = (80, 6)

    # Spacing
    ICON_SPACING = 6
    AMMO_SPACING = 8

    # Transitions
    STAMINA_HIDE_DELAY = 1.0
    STAMINA_FADE_DURATION = 0.2


class BossHealthSettings:
    FRAME_PATH = "assets/ui/boss_health_frame.png"
    FILL_PATH = "assets/ui/boss_health_fill.png"

    WIDTH = 200

    OFFSET_X = 0
    OFFSET_Y = 10

    FILL_START_X = 104
    FILL_END_X = 600

    HIDE_DELAY = 10.0
    FADE_DURATION = 0.3


class HUDEffectsSettings:
    # Damage indicators
    DAMAGE_COLOR = (255, 0, 0)
    DAMAGE_OPACITY = 128
    DAMAGE_DURATION = 0.3

    DAMAGE_DISTANCE = 20
    DAMAGE_TRIANGLE_WIDTH = 12
    DAMAGE_TRIANGLE_HEIGHT = 8

    # Low health vignette
    LOW_HEALTH_THRESHOLD = 30

    VIGNETTE_COLOR = (180, 0, 0)
    VIGNETTE_OPACITY = 110
    VIGNETTE_START = 0.55
    VIGNETTE_FALLOFF = 1.5
    VIGNETTE_FADE_IN_DURATION = 0.25
    VIGNETTE_FADE_OUT_DURATION = 0.8


# GAME SEQUENCES

class LoadingSettings:
    DURATION = 4.0
    FONT_SIZE = 18
    TEXT_COLOR = ThemeSettings.TEXT_COLOR
    BACKGROUND_COLOR = ThemeSettings.BACKGROUND_COLOR


class CinematicSettings:
    DURATION = 2.0
    DISTANCE = 1.5
    HEIGHT = 1.2

    ANGLE_OFFSET = 60.0
    PITCH_OFFSET = 8.0


class WinSettings:
    HOLD_DURATION = 8.0
    FADE_DURATION = 3.0


class CreditsSettings:
    SCROLL_SPEED = 20.0

    TITLE_FONT_SIZE = 28
    HEADING_FONT_SIZE = 22
    TEXT_FONT_SIZE = 18

    TITLE_COLOR = ThemeSettings.TITLE_COLOR
    HEADING_COLOR = ThemeSettings.TEXT_COLOR
    TEXT_COLOR = ThemeSettings.TEXT_COLOR

    LINE_SPACING = 8
    SECTION_SPACING = 40

    FADE_IN_DURATION = 1.0
    FADE_DURATION = 1.0

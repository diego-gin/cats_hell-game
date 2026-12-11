
class GameSettings:
    TITLE = "Cat FPS"
    FPS = 60


class DisplaySettings:
    OPENGL_VERSION = (3, 3)
    WINDOW_SIZE = (1280, 720)
    INTERNAL_SIZE = (640, 360)


class RenderSettings:
    # Projection
    FOV = 90
    NEAR_PLANE = 0.05
    FAR_PLANE = 32.0

    # Colors
    SKY_COLOR = (110, 155, 190)

    # Shadow
    SHADOW_RADIUS = 0.25
    SHADOW_OPACITY = 0.55
    SHADOW_SOFTNESS = 0.5
    SHADOW_OFFSET = 0.002

    # Blood
    BLOOD_POOL_RADIUS = 0.5
    BLOOD_POOL_GROWTH_TIME = 2.0


class PhysicsSettings:
    GRAVITY = 9.8
    COLLISION_ITERATIONS = 4
    COLLISION_EPSILON = 0.0001

    # Movement
    STEP_HEIGHT = 0.1


class PlayerSettings:
    HEIGHT = 0.90

    # Movement
    SPEED = 2.0
    RADIUS = 0.2
    STEP_DISTANCE = 0.5
    
    # Camera
    CAMERA_HEIGHT = 0.75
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
    STAMINA_RECOVERY_TIME = 4.0

    # Combat
    MAX_HEALTH = 100


class EnemySettings:
    SCALE = 0.6

    FIELD_OF_VIEW = 90.0
    EYE_HEIGHT_RATIO = 0.9
    DETECTION_RADIUS = 7.0

    MELEE_ATTACK_RADIUS = 0.8
    MELEE_ATTACK_ANGLE = 90.0
    RANGED_ATTACK_RADIUS = 5.0

    IDLE_DURATION = (2.0, 4.0)
    WANDER_DURATION = (0.5, 2.0)

    NAVIGATION_DISTANCE = 0.4
    NAVIGATION_INTERVAL = 0.4
    NAVIGATION_ANGLES = (30, -30, 60, -60, 90, -90, 120, -120)
    

class AnimationSettings:
    FPS = 12


class DeathSettings:
    SPRITE_ANGLE_OFFSET = -45.0

    # Camera
    CAMERA_DURATION = 2.0
    CAMERA_DISTANCE = 1.5
    CAMERA_HEIGHT = 1.2
    CAMERA_ANGLE_OFFSET = 0.0
    CAMERA_YAW_OFFSET = -5.0
    CAMERA_PITCH_OFFSET = 8.0
    CAMERA_COLLISION_STEP = 0.05


class LoadingSettings:
    DURATION = 4.0
    FONT_SIZE = 18
    TEXT_COLOR = (220, 220, 220)
    BACKGROUND_COLOR = (20, 20, 20)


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
    MUSIC_VOLUME = 0.7
    SFX_VOLUME = 0.8

    # Music
    MUSIC_FADE_IN = 1000
    MUSIC_FADE_OUT = 1000

    # Spatial audio
    SOUND_RANGE = 6.0
    SOUND_ACTIVATION_RANGE = 7.0


class MenuSettings:

    class Main:
        BACKGROUND_COLOR = (20, 20, 20)

        BUTTON_SIZE = 18
        BUTTON_COLOR = (220, 220, 220)
        BUTTON_HOVER_COLOR = (255, 190, 80)
        BUTTON_POSITION_Y = 0.50
        BUTTON_SPACING = 30

    class Pause:
        BUTTON_SIZE = 18
        BUTTON_COLOR = (220, 220, 220)
        BUTTON_HOVER_COLOR = (255, 190, 80)
        BUTTON_POSITION_Y = 0.56
        BUTTON_SPACING = 26

        TITLE_FONT_SIZE = 28
        TITLE_COLOR = (220, 220, 220)

        OVERLAY_COLOR = (0, 0, 0, 150)
        PANEL_COLOR = (20, 20, 20)
        BORDER_COLOR = (40, 40, 40)
        PANEL_SIZE = (280, 160)

    class Death:
        BUTTON_SIZE = 18
        BUTTON_COLOR = (210, 210, 210)
        BUTTON_HOVER_COLOR = (255, 255, 255)
        BUTTON_POSITION_Y = 0.70
        BUTTON_SPACING = 32

        TITLE_FONT_SIZE = 48
        TITLE_COLOR = (180, 20, 20)
        TITLE_POSITION_Y = 0.30

        FADE_DURATION = 0.8
        FADE_OPACITY = 0.5


class UISettings:
    
    CROSSHAIR_COLOR = (255, 255, 255)

    # Cursor
    CURSOR_PATH = "assets/ui/cursor.png"
    CURSOR_SIZE = (36, 36)
    CURSOR_HOTSPOT = (0, 0)
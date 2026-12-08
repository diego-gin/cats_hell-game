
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


class PlayerSettings:
    # Movement
    SPEED = 2.0
    RADIUS = 0.2
    COLLISION_ITERATIONS = 4
    COLLISION_EPSILON = 0.0001
    STEP_HEIGHT = 0.1

    # Camera
    CAMERA_HEIGHT = 0.75
    MAX_PITCH = 85.0
    MOUSE_SENSITIVITY = 0.003
    MOUSE_SENSITIVITY_Y = 0.12

    # Jump
    GRAVITY = 9.8
    JUMP_SPEED = 3.5

    # Crouch
    CROUCH_HEIGHT = 0.40
    CROUCH_SPEED = 1.5
    CROUCH_TRANSITION_SPEED = 2.0

    # Sprint
    SPRINT_SPEED = 5.0
    SPRINT_DURATION = 2.0
    SPRINT_DECAY_DURATION = 1.0
    STAMINA_RECOVERY_TIME = 4.0


class EnemySettings:
    SCALE = 0.6


class AnimationSettings:
    FPS = 12


class UISettings:
    BACKGROUND_COLOR = (25, 25, 25)
    CROSSHAIR_COLOR = (255, 255, 255)

    # Menu
    MENU_FONT_SIZE = 18
    MENU_TEXT_COLOR = (220, 220, 220)
    MENU_HOVER_COLOR = (255, 190, 80)

    # Pause menu
    PAUSE_OVERLAY_COLOR = (0, 0, 0, 150)
    PAUSE_PANEL_COLOR = (25, 25, 25)
    PAUSE_BORDER_COLOR = (100, 100, 100)
    PAUSE_PANEL_SIZE = (340, 180)
    PAUSE_TITLE_FONT_SIZE = 32

    # Cursor
    CURSOR_PATH = "assets/ui/cursor.png"
    CURSOR_SIZE = (36, 36)
    CURSOR_HOTSPOT = (0, 0)

import math
import moderngl

from pathlib import Path

from settings import RenderSettings, DisplaySettings

from entity.animation import (
    load_animation,
    get_animation_direction,
    load_character_settings,
    load_animation_settings,
    calculate_base_scale,
    calculate_render_scale,
    Animation,
)

from .sprites import (
    load_sprite_texture,
    create_billboard,
)

from .camera import perspective, view_matrix
from .display import Display
from .geometry import create_world_geometry
from .shadows import Shadow
from .sky import Sky
from .textures import (
    load_texture_settings,
    load_world_textures,
)


class Renderer:
    def __init__(self):
        self.context = moderngl.create_context()

        screen_program = self.load_shaders("screen")

        self.display = Display(self.context, screen_program)


    def initialize_gameplay(self):
        self.program = self.load_shaders("world")

        self.sprite_program = self.load_shaders("sprite")
        self.sprite_program["sprite_texture"].value = 0

        shadow_program = self.load_shaders("shadow")
        self.shadow = Shadow(self.context, shadow_program,)

        self.sky_program = self.load_shaders("sky")
        self.sky = None

        self.display.create_framebuffer()

        width, height = DisplaySettings.INTERNAL_SIZE
        aspect = width / height

        self.projection = perspective(
            RenderSettings.FOV, aspect, RenderSettings.NEAR_PLANE, RenderSettings.FAR_PLANE
        )

        self.vertex_arrays = {}
        self.textures = {}
        self.texture_settings = {}

        self.surface_textures = {
            "wall": "brick",
            "floor": "tiled_stone",
            "roof": "grey_roof",
        }

        self.program["surface_texture"].value = 0        


    def load_shaders(self, name):
        directory = Path(__file__).parent / "shaders"

        vertex_shader = (directory / f"{name}.vert").read_text()

        fragment_shader = (directory / f"{name}.frag").read_text()

        return self.context.program(
            vertex_shader=vertex_shader,
            fragment_shader=fragment_shader,
        )


    def create_geometry(self, vertices):
        vertex_buffer = self.context.buffer(vertices.tobytes())

        vertex_array = self.context.vertex_array(
            self.program,
            [
                (
                    vertex_buffer,
                    "3f 2f",
                    "in_position",
                    "in_uv",
                ),
            ],
        )

        return vertex_array


    def configure_fog(self, fog):
        red, green, blue = fog["color"]

        color = (
            red / 255,
            green / 255,
            blue / 255,
        )

        self.program["fog_enabled"].value = fog["enabled"]
        self.program["fog_color"].value = color
        self.program["fog_start"].value = fog["start"]
        self.program["fog_end"].value = fog["end"]
        self.program["fog_intensity"].value = fog["intensity"]


    def configure_lighting(self, lighting):
        luminosity = lighting["luminosity"]

        red, green, blue = lighting["light_color"]

        normalized_color = (
            red / 255,
            green / 255,
            blue / 255,
        )

        self.program["luminosity"].value = luminosity
        self.program["light_color"].value = normalized_color


    def load_test_sprite(self):
        directory = (
            Path(__file__).resolve().parents[2]
            / "assets"
            / "sprites"
            / "enemies"
            / "woman"
        )

        self.sprite_animation = load_animation(
            directory / "walk.json"
        )

        settings = load_character_settings()

        character = settings["characters"]["woman"]

        self.sprite_offset_z = character.get("offset_z", 0.0)

        reference_name = character["reference_animation"]

        reference_animation = load_animation(
            directory / f"{reference_name}.json"
        )

        base_scale = calculate_base_scale(
            character["height"],
            reference_animation,
        )

        animations = load_animation_settings()

        animation_settings = animations["woman"]["walk"]

        animation_scale = animation_settings.get(
            "scale_multiplier", 1.0
        )

        self.test_animation = Animation(
            self.sprite_animation,
            animation_settings,
        )
        
        global_scale = settings["enemy_scale"]

        self.sprite_scale = calculate_render_scale(
            base_scale,
            animation_scale,
            global_scale,
        )

        self.sprite_texture = load_sprite_texture(
            self.context,
            directory / "walk.png",
        )

        self.sprite_buffer = self.context.buffer(
            reserve=6 * 5 * 4,
            dynamic=True,
        )

        self.sprite_vertex_array = self.context.vertex_array(
            self.sprite_program,
            [
                (
                    self.sprite_buffer,
                    "3f 2f",
                    "in_position",
                    "in_uv",
                ),
            ],
        )


    def render_test_shadow(self, view):
        position = (4.5, 4.5, 0.0)

        radius = RenderSettings.SHADOW_RADIUS
        opacity = RenderSettings.SHADOW_OPACITY

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        self.display.framebuffer.depth_mask = False

        self.shadow.render(
            position,
            radius,
            opacity,
            self.projection,
            view,
        )

        self.display.framebuffer.depth_mask = True

        self.context.disable(moderngl.BLEND)


    def render_test_sprite(self, view, camera_position):
        position = (4.5, 4.5, self.sprite_offset_z)
        size = (self.sprite_scale, self.sprite_scale)
        entity_angle = 0.0

        direction = get_animation_direction(
            position,
            entity_angle,
            camera_position,
        )

        frame = self.test_animation.get_frame(direction)

        dx = position[0] - camera_position[0]
        dy = position[1] - camera_position[1]

        billboard_angle = math.atan2(dy, dx)

        vertices = create_billboard(
            position,
            billboard_angle,
            size,
            frame,
        )

        self.sprite_buffer.write(vertices.tobytes())

        self.sprite_program["projection"].write(
            self.projection.T.tobytes()
        )

        self.sprite_program["view"].write(
            view.T.tobytes()
        )

        self.sprite_texture.use(location=0)

        self.sprite_vertex_array.render(moderngl.TRIANGLES)


    def load_world(self, obstacles, width, height, fog, sky, lighting):
        geometry = create_world_geometry(
            obstacles, width, height
        )

        for name, vertices in geometry.items():
            if vertices.size == 0:
                continue

            vertex_array = self.create_geometry(vertices)

            self.vertex_arrays[name] = vertex_array

        self.texture_settings = load_texture_settings()

        self.textures = load_world_textures(
            self.context,
            self.texture_settings,
        )

        self.configure_fog(fog)

        self.configure_lighting(lighting)

        if sky is not None:
            self.sky = Sky(
                self.context,
                self.sky_program,
                self.projection,
                sky,
            )
        else:
            self.sky = None

        self.load_test_sprite()   


    def render_world(self, camera_position, angle, pitch):
        self.display.begin_scene()

        self.program["camera_position"].value = camera_position 

        view = view_matrix(camera_position, angle, pitch)

        self.program["projection"].write(self.projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())

        red, green, blue = RenderSettings.SKY_COLOR

        color = (
            red / 255,
            green / 255,
            blue / 255,
        )

        self.context.clear(*color)

        if self.sky is not None:
            self.sky.render(view)

        for name, vertex_array in self.vertex_arrays.items():
            texture_name = self.surface_textures[name]

            texture = self.textures[texture_name]
            settings = self.texture_settings[texture_name]

            scale = settings["scale"]

            self.program["texture_scale"].value = scale

            texture.use(location=0)

            vertex_array.render(moderngl.TRIANGLES)

        self.render_test_shadow(view)

        self.render_test_sprite(view, camera_position)


    def present(self, canvas, screen_size, gameplay):
        self.display.present(canvas, screen_size, gameplay)
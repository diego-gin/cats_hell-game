
import math
import moderngl
from pathlib import Path

from settings import RenderSettings, DisplaySettings

from .camera import perspective, view_matrix
from .display import Display
from .geometry import create_world_geometry
from .shadows import Shadow
from .decals import Decal
from .sky import Sky
from .sprites import (load_sprite_texture, create_billboard, calculate_billboard_tilt,)
from .textures import (load_texture_settings, load_world_textures,)
from entity.animation import get_animation_direction
from entity.resources import load_character_resources


class Renderer:
    def __init__(self):
        self.context = moderngl.create_context()

        screen_program = self.load_shaders("screen")

        self.display = Display(self.context, screen_program)


    def initialize_gameplay(self):
        self.program = self.load_shaders("world")

        self.character_resources = {}
        self.character_textures = {}

        self.sprite_program = self.load_shaders("sprite")
        self.sprite_program["sprite_texture"].value = 0

        shadow_program = self.load_shaders("shadow")
        self.shadow = Shadow(self.context, shadow_program,)

        decal_program = self.load_shaders("decal")

        root = Path(__file__).resolve().parents[2]
        pool_path = root / "assets/sprites/effects/blood/pool.png"

        pool_texture = load_sprite_texture(
            self.context,
            pool_path,
        )

        self.blood_pool = Decal(
            self.context,
            decal_program,
            pool_texture,
        )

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

        self.initialize_sprites()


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

        color = (red / 255, green / 255, blue / 255,)

        programs = (
            self.program,
            self.sprite_program,
            self.blood_pool.program,
        )

        for program in programs:
            program["fog_enabled"].value = fog["enabled"]
            program["fog_color"].value = color
            program["fog_start"].value = fog["start"]
            program["fog_end"].value = fog["end"]
            program["fog_intensity"].value = fog["intensity"]

        shadow_program = self.shadow.program

        shadow_program["fog_enabled"].value = fog["enabled"]
        shadow_program["fog_start"].value = fog["start"]
        shadow_program["fog_end"].value = fog["end"]
        shadow_program["fog_intensity"].value = fog["intensity"]    


    def configure_lighting(self, lighting):
        luminosity = lighting["luminosity"]

        red, green, blue = lighting["light_color"]

        normalized_color = (red / 255, green / 255, blue / 255,)

        programs = (
            self.program,
            self.sprite_program,
            self.blood_pool.program,
        )

        for program in programs:
            program["luminosity"].value = luminosity
            program["light_color"].value = normalized_color


    def load_character(self, name):
        if name in self.character_resources:
            return

        resources = load_character_resources(name)

        textures = {}

        for animation_name, resource in resources["animations"].items():
            texture = load_sprite_texture(
                self.context,
                resource["texture_path"],
            )

            textures[animation_name] = texture

        self.character_resources[name] = resources
        self.character_textures[name] = textures


    def initialize_sprites(self):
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


    def render_shadow(self, position, view):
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


    def render_blood_pool(self, position, radius, view):
        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        self.display.framebuffer.depth_mask = False
        self.context.depth_func = "<="

        self.blood_pool.render(
            position,
            radius,
            self.projection,
            view,
        )

        self.context.depth_func = "<"
        self.display.framebuffer.depth_mask = True

        self.context.disable(moderngl.BLEND)


    def render_sprite(self, entity, view, camera_position):
        x, y, z = entity.get_position()

        resource = entity.resources["animations"][entity.animation_name]

        direction = get_animation_direction(
            entity.get_position(),
            entity.angle,
            camera_position,
        )

        animation_offset_z = resource["settings"].get("offset_z", 0.0)

        ground_offset = resource["ground_offsets"].get(direction, 0.0)

        offset_z = (
            ground_offset
            + entity.offset_z
            + animation_offset_z
        )

        position = (x, y, z + offset_z)

        frame = entity.animation.get_frame(direction)

        scale = resource["scale"]
        size = (scale, scale)

        dx = x - camera_position[0]
        dy = y - camera_position[1]

        billboard_angle = math.atan2(dy, dx)

        settings = resource["settings"]

        tilt = 0.0

        if settings.get("adaptive_tilt", False):
            max_tilt = settings.get("max_tilt", 75.0)

            tilt = calculate_billboard_tilt(
                position,
                camera_position,
                max_tilt,
            )

        horizontal_offsets = settings.get("offset_x", {})
        offset_x = horizontal_offsets.get(direction, 0.0)
        offset_x /= 256.0    

        vertices = create_billboard(
            position,
            billboard_angle,
            size,
            frame,
            tilt,
            offset_x,
        )

        texture = self.character_textures[entity.name][entity.animation_name]

        self.sprite_buffer.write(vertices.tobytes())

        self.sprite_program["projection"].write(
            self.projection.T.tobytes()
        )

        self.sprite_program["view"].write(
            view.T.tobytes()
        )

        texture.use(location=0)

        self.sprite_vertex_array.render(moderngl.TRIANGLES)


    def load_world(self, obstacles, width, height, fog, sky, lighting):
        geometry = create_world_geometry(
            obstacles, width, height
        )

        self.blood_pool.load_geometry(geometry)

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


    def render_world(self, camera_position, angle, pitch, entities):
        self.display.begin_scene()

        self.program["camera_position"].value = camera_position
        self.sprite_program["camera_position"].value = camera_position
        self.shadow.program["camera_position"].value = camera_position
        self.blood_pool.program["camera_position"].value = camera_position

        view = view_matrix(camera_position, angle, pitch)

        self.program["projection"].write(self.projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())

        red, green, blue = RenderSettings.SKY_COLOR

        color = (red / 255, green / 255, blue / 255,)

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

        for entity in entities:
            if entity.animation_state != "death":
                continue

            if not entity.animation.finished or not entity.grounded:
                continue

            resource = entity.resources["animations"][entity.animation_name]
            settings = resource["settings"]

            offset = settings.get("blood_pool_offset", 0.0)

            x, y = entity.position

            x += math.cos(entity.angle) * offset
            y += math.sin(entity.angle) * offset

            position = (x, y, entity.support_height)

            growth_time = RenderSettings.BLOOD_POOL_GROWTH_TIME

            progress = min(entity.blood_pool_time / growth_time, 1.0)

            radius = RenderSettings.BLOOD_POOL_RADIUS * progress

            if radius > 0:
                self.render_blood_pool(position, radius, view)

        for entity in entities:
            if entity.animation_state == "death":
                continue

            x, y = entity.position
            shadow_position = (x, y, entity.support_height)

            self.render_shadow(shadow_position, view)

        for entity in entities:
            self.render_sprite(entity, view, camera_position)


    def present(self, canvas, screen_size, gameplay):
        self.display.present(canvas, screen_size, gameplay)
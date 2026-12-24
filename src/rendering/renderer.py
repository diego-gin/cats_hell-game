import hashlib
import math
from pathlib import Path

import moderngl
import numpy as np

from settings import ROOT_DIR
import settings as cfg

from debug.settings import DebugSettings

from effects.blood import Blood

from entity import resources as res
from entity.animation import get_animation_direction

from spatial import apply_pivot_displacement

from . import sprites
from .camera import perspective, view_matrix
from .display import Display
from .frustum import Frustum
from .geometry import create_mesh_geometry
from .lighting import Lighting
from .occlusion import OcclusionCulling
from .shadows import Shadow
from .sky import Sky
from .textures import load_embedded_texture


class Renderer:
    def __init__(self):
        self.context = moderngl.create_context()

        screen_program = self.load_shaders("screen")
        viewmodel_program = self.load_shaders("viewmodel")

        self.display = Display(
            self.context,
            screen_program,
            viewmodel_program,
        )

    def initialize_gameplay(self):
        self.program = self.load_shaders("world")

        self.character_resources = {}
        self.character_textures = {}
        self.item_resources = {}
        self.item_textures = {}

        self.sprite_program = self.load_shaders("sprite")
        self.sprite_program["sprite_texture"].value = 0
        self.sprite_program["scene_depth"].value = 1
        self.sprite_program["sprite_resolution"].value = (
            cfg.DisplaySettings.SPRITE_RESOLUTION
        )

        self.instanced_sprite_program = self.load_shaders(
            "sprite",
            vertex_name="sprite_instanced",
        )

        program = self.instanced_sprite_program

        program["sprite_texture"].value = 0
        program["particle_texture"].value = 2
        program["use_texture_array"].value = False
        program["scene_depth"].value = 1
        program["sprite_resolution"].value = cfg.DisplaySettings.SPRITE_RESOLUTION
        program["min_light"].value = 0.0

        shadow_program = self.load_shaders("shadow")
        self.shadow = Shadow(
            self.context,
            shadow_program,
        )

        self.blood = Blood(self.context, self.load_shaders)

        self.enemy_muzzle_textures = []

        directory = ROOT_DIR / "assets" / "sprites" / "effects" / "muzzle_flash"

        for path in sorted(directory.glob("*.png")):
            texture = sprites.load_sprite_texture(
                self.context,
                path,
                smooth=True,
            )

            self.enemy_muzzle_textures.append(texture)

        self.sky_program = self.load_shaders("sky")
        self.sky = None

        self.display.create_framebuffer()
        self.display.create_sprite_framebuffer()

        width, height = cfg.DisplaySettings.INTERNAL_RESOLUTION
        aspect = width / height

        self.projection = perspective(
            cfg.RenderSettings.FOV,
            aspect,
            cfg.RenderSettings.NEAR_PLANE,
            cfg.RenderSettings.FAR_PLANE,
        )

        self.current_fov = cfg.RenderSettings.FOV

        self.world_meshes = []
        
        self.collider_debug = None
        if DebugSettings.ENABLED:
            from debug.collider_debug import ColliderDebug

            self.collider_debug = ColliderDebug(self.context)

        self.frustum = Frustum()

        self.occlusion = None

        if cfg.RenderSettings.OCCLUSION_CULLING:
            self.occlusion = OcclusionCulling(
                self.context,
                self.load_shaders("occlusion"),
            )

        self.lighting = Lighting(
            self.context,
            self.load_shaders("beam"),
        )

        self.textures = {}

        self.program["surface_texture"].value = 0
        self.program["emission_texture"].value = 3
        self.program["normal_texture"].value = 4
        self.program["metallic_roughness_texture"].value = 5
        self.program["occlusion_texture"].value = 6

        self.initialize_sprites()

    def load_shaders(self, name, vertex_name=None):
        directory = Path(__file__).parent / "shaders"

        vertex_shader = (directory / f"{vertex_name or name}.vert").read_text()
        fragment_shader = (directory / f"{name}.frag").read_text()

        if "#include lighting" in fragment_shader:
            lighting_source = (directory / "lighting.glsl").read_text()

            lighting_source = lighting_source.replace(
                "__MAX_LOCAL_LIGHTS__",
                str(cfg.RenderSettings.MAX_LOCAL_LIGHTS),
            )

            fragment_shader = fragment_shader.replace(
                "#include lighting",
                lighting_source,
            )

        if vertex_name == "sprite_instanced":
            fragment_shader = fragment_shader.replace(
                "#version 330 core",
                "#version 330 core\n#define INSTANCED",
                1,
            )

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

        return vertex_array, vertex_buffer

    def configure_fog(self, fog):
        red, green, blue = fog["color"]

        color = (
            red / 255,
            green / 255,
            blue / 255,
        )

        programs = (
            self.program,
            self.sprite_program,
            self.instanced_sprite_program,
            *self.blood.get_programs(),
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

        normalized_color = (
            red / 255,
            green / 255,
            blue / 255,
        )

        programs = (
            self.program,
            self.sprite_program,
            self.instanced_sprite_program,
            self.display.viewmodel_program,
            *self.blood.get_programs(),
        )

        for program in programs:
            program["luminosity"].value = luminosity
            program["light_color"].value = normalized_color

    def configure_flash_light(self, position, intensity):
        color = cfg.MuzzleFlashSettings.LIGHT_COLOR
        radius = cfg.MuzzleFlashSettings.LIGHT_RADIUS

        world_intensity = intensity * cfg.MuzzleFlashSettings.LIGHT_INTENSITY

        viewmodel_intensity = (
            intensity * cfg.MuzzleFlashSettings.VIEWMODEL_LIGHT_INTENSITY
        )

        self.program["flash_position"].value = position
        self.program["flash_color"].value = color
        self.program["flash_radius"].value = radius
        self.program["flash_intensity"].value = world_intensity

        program = self.display.viewmodel_program

        program["flash_color"].value = color
        program["flash_intensity"].value = viewmodel_intensity

    def load_character(self, name):
        if name in self.character_resources:
            return

        resources = res.load_character_resources(name)

        textures = {}

        for animation_name, resource in resources["animations"].items():
            texture = sprites.load_sprite_texture(
                self.context,
                resource["texture_path"],
            )

            textures[animation_name] = texture

        self.character_resources[name] = resources
        self.character_textures[name] = textures

    def load_item(self, name):
        if name in self.item_resources:
            return

        resources = res.load_item_resources(name)

        texture = sprites.load_sprite_texture(
            self.context,
            resources["texture_path"],
            smooth=True,
        )

        self.item_resources[name] = resources
        self.item_textures[name] = texture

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

        quad = np.array(
            [
                (0.0, 0.0),
                (1.0, 0.0),
                (1.0, 1.0),
                (0.0, 0.0),
                (1.0, 1.0),
                (0.0, 1.0),
            ],
            dtype="f4",
        )

        self.instance_quad_buffer = self.context.buffer(quad.tobytes())

        self.instance_buffer = self.context.buffer(
            reserve=cfg.BloodSettings.PARTICLE_LIMIT * 6 * 4,
            dynamic=True,
        )

        self.instance_vertex_array = self.context.vertex_array(
            self.instanced_sprite_program,
            [
                (
                    self.instance_quad_buffer,
                    "2f",
                    "in_uv",
                ),
                (
                    self.instance_buffer,
                    "3f 1f 1f 1f /i",
                    "instance_position",
                    "instance_size",
                    "instance_rotation",
                    "instance_layer",
                ),
            ],
        )

    def render_shadow(self, position, view):
        radius = cfg.RenderSettings.SHADOW_RADIUS
        opacity = cfg.RenderSettings.SHADOW_OPACITY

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

    def is_character_visible(self, entity):
        if entity.animation_state == "death":
            return True

        if entity.has_muzzle_flash():
            return True

        resource = entity.resources["animations"][entity.animation_name]

        scale = resource["scale"]
        settings = resource["settings"]

        animation_offset = settings.get("offset_z", 0.0)

        ground_offsets = resource["ground_offsets"].values()
        ground_offset = max(map(abs, ground_offsets), default=0.0)

        horizontal_offsets = settings.get("offset_x", {}).values()
        horizontal_offset = max(map(abs, horizontal_offsets), default=0.0)
        horizontal_offset /= 256.0

        radius = (
            scale * (2.0 + horizontal_offset)
            + abs(entity.offset_z)
            + abs(animation_offset)
            + ground_offset
        )

        return self.frustum.intersects_sphere(
            entity.get_position(),
            radius,
        )

    def prepare_character(self, entity, camera_position):
        x, y, z = entity.get_position()

        resource = entity.resources["animations"][entity.animation_name]

        sprite_angle = entity.angle

        if "default" in entity.animation.directions:
            direction = "default"
        else:
            direction = get_animation_direction(
                entity.get_position(),
                sprite_angle,
                camera_position,
            )

        frame = entity.animation.get_frame(direction)

        scale = resource["scale"]
        size = (scale, scale)

        settings = resource["settings"]

        animation_offset_z = settings.get("offset_z", 0.0)
        ground_offset = resource["ground_offsets"].get(direction, 0.0)

        if settings.get("ground_reference") == "frame":
            bottom = frame["bounds"][3]
            ground_offset = -(1.0 - bottom) * scale

        offset_z = ground_offset + entity.offset_z + animation_offset_z

        position = (x, y + offset_z, z)

        dx = x - camera_position[0]
        dz = z - camera_position[2]

        billboard_angle = math.atan2(-dx, -dz)

        tilt = 0.0

        if settings.get("adaptive_tilt", False):
            max_tilt = settings.get("max_tilt", 75.0)

            tilt = sprites.calculate_billboard_tilt(
                position,
                camera_position,
                max_tilt,
            )

        horizontal_offsets = settings.get("offset_x", {})

        offset_x = horizontal_offsets.get(direction, 0.0)
        offset_x /= 256.0

        if (
            entity.animation_state == "death"
            and entity.animation.finished
            and resource["settings"].get("directional", True)
        ):
            animation = entity.animation

            if animation.pivot_displacement is None:
                correction = sprites.calculate_center_pivot(frame)
                displacement = (offset_x - correction) * scale

                relative_angle = billboard_angle - sprite_angle

                lateral = displacement * math.cos(relative_angle)
                longitudinal = displacement * math.sin(relative_angle)

                animation.pivot_displacement = (lateral, longitudinal)

            position = apply_pivot_displacement(
                position,
                sprite_angle,
                animation.pivot_displacement,
            )

            offset_x = sprites.calculate_center_pivot(frame)

        vertices = sprites.create_billboard(
            position,
            billboard_angle,
            size,
            frame,
            tilt,
            offset_x,
        )

        texture = self.character_textures[entity.name][entity.animation_name]

        muzzle_position = None

        if entity.name == "elite" and entity.has_muzzle_flash():
            positions = settings.get("muzzle_positions", {})
            point = positions.get(direction)

            if point is not None:
                muzzle_position = sprites.get_billboard_point(
                    vertices,
                    frame,
                    point,
                )

        return vertices, texture, muzzle_position

    def render_sprite(self, vertices, texture, min_light=0.0, opacity=1.0):
        positions = vertices.reshape(-1, 5)[:, :3]

        minimum = positions.min(axis=0)
        maximum = positions.max(axis=0)

        if not self.frustum.intersects_bounds(minimum, maximum):
            return

        lights = self.lighting.select_local((minimum, maximum))

        self.lighting.configure_local(
            self.sprite_program,
            lights,
        )

        self.sprite_buffer.orphan()
        self.sprite_buffer.write(vertices.tobytes())

        if min_light != self.sprite_min_light:
            self.sprite_program["min_light"].value = min_light
            self.sprite_min_light = min_light

        if opacity != self.sprite_opacity:
            self.sprite_program["opacity"].value = opacity
            self.sprite_opacity = opacity

        texture.use(location=0)

        self.sprite_vertex_array.render(moderngl.TRIANGLES)

    def render_sprite_instances(self, effects, view):
        program = self.instanced_sprite_program

        program["projection"].write(self.projection.T.tobytes())

        program["view"].write(view.T.tobytes())

        right = view[0, :3]
        up = view[1, :3]

        program["camera_right"].value = tuple(right)
        program["camera_up"].value = tuple(up)

        particles = self.blood.particles
        texture_array = particles.texture_array
        texture_layers = particles.texture_layers

        current_key = None
        current_texture = None
        current_lights = None
        current_opacity = 1.0

        instances = []

        for position, texture, size, rotation, opacity in effects:
            center = np.asarray(position, dtype="f4")

            cosine = math.cos(rotation)
            sine = math.sin(rotation)

            rotated_right = right * cosine + up * sine
            rotated_up = up * cosine - right * sine

            extent = (np.abs(rotated_right) + np.abs(rotated_up)) * (size * 0.5)

            minimum = center - extent
            maximum = center + extent

            if not self.frustum.intersects_bounds(minimum, maximum):
                continue

            lights = self.lighting.select_local((minimum, maximum))

            layer = texture_layers.get(id(texture), -1)

            if layer >= 0:
                batch_texture = texture_array
            else:
                batch_texture = texture

            key = (
                id(batch_texture),
                tuple(id(light) for light in lights),
                opacity,
            )

            if key != current_key:
                if instances:
                    self.draw_sprite_instances(
                        instances,
                        current_texture,
                        current_lights,
                        current_opacity,
                    )

                instances = []

                current_key = key
                current_texture = batch_texture
                current_lights = lights
                current_opacity = opacity

            instances.append((*position, size, rotation, layer))

        if instances:
            self.draw_sprite_instances(
                instances,
                current_texture,
                current_lights,
                current_opacity,
            )

    def draw_sprite_instances(self, instances, texture, lights, opacity):
        program = self.instanced_sprite_program

        self.lighting.configure_local(program, lights)

        program["opacity"].value = opacity

        data = np.asarray(instances, dtype="f4")

        capacity = max(self.instance_buffer.size, data.nbytes)

        self.instance_buffer.orphan(capacity)
        self.instance_buffer.write(data)

        use_array = texture is self.blood.particles.texture_array

        program["use_texture_array"].value = use_array

        if use_array:
            texture.use(location=2)
        else:
            texture.use(location=0)

        self.instance_vertex_array.render(
            mode=moderngl.TRIANGLES,
            vertices=6,
            instances=len(instances),
        )

    def render_enemy_muzzle_flash(self, entity, position, view):
        if position is None or not self.enemy_muzzle_textures:
            return

        index = int(entity.muzzle_flash_variant * len(self.enemy_muzzle_textures))

        texture = self.enemy_muzzle_textures[index]

        position = position + view[2, :3] * 0.015

        vertices = sprites.create_effect_billboard(
            position,
            cfg.MuzzleFlashSettings.ELITE_SIZE,
            0.0,
            view,
        )

        self.render_sprite(
            vertices,
            texture,
            min_light=1.0,
        )

    def is_item_visible(self, item):
        radius = item.scale * 1.12 + 0.0001

        return self.frustum.intersects_sphere(
            item.position,
            radius,
        )

    def prepare_item(self, item, camera_position):
        x, y, z = item.position

        dx = x - camera_position[0]
        dz = z - camera_position[2]

        billboard_angle = math.atan2(-dx, -dz)

        frame = item.animation.get_frame()

        scale = item.scale
        size = (scale, scale)

        vertices = sprites.create_billboard(
            item.position,
            billboard_angle,
            size,
            frame,
        )

        texture = self.item_textures[item.name]

        return vertices, texture

    def get_world_texture(self, image):
        if image is None:
            return None

        image = image.convert("RGBA")
        image_data = image.tobytes()

        image_hash = hashlib.sha256(image_data).hexdigest()

        texture_key = (image.size, image_hash)

        if texture_key not in self.textures:
            self.textures[texture_key] = load_embedded_texture(
                self.context,
                image,
            )

        return self.textures[texture_key]

    def get_batch_cell(self, bounds):
        minimum, maximum = bounds
        center = (minimum + maximum) * 0.5

        size = cfg.RenderSettings.BATCH_CELL_SIZE

        x = math.floor(center[0] / size)
        z = math.floor(center[2] / size)

        return x, z

    def prepare_world_batches(self, objects):
        batches = {}

        for obj in objects:
            for mesh in obj.get("meshes", []):
                vertices = create_mesh_geometry(mesh)

                if vertices.size == 0:
                    continue

                material = mesh["material"]

                texture = self.get_world_texture(material.get("texture"))
                color = tuple(value / 255 for value in material["albedo_color"])

                alpha = material["alpha"]
                opacity = 1.0 - material["object_transparency"]
                transparency = material["transparency"]
                threshold = material["alpha_scissor_threshold"]
                cull_mode = material["cull_mode"]

                emission_color = tuple(material["emission_color"])
                emission_strength = material["emission_strength"]
                emission_texture = self.get_world_texture(material["emission_texture"])

                normal_texture = self.get_world_texture(material["normal_texture"])
                normal_scale = material["normal_scale"]

                metallic = material["metallic"]
                roughness = material["roughness"]
                metallic_roughness_texture = self.get_world_texture(
                    material["metallic_roughness_texture"]
                )
                occlusion_texture = self.get_world_texture(
                    material["occlusion_texture"]
                )
                occlusion_strength = material["occlusion_strength"]

                blended = transparency in (1, 3, 4) or opacity < 1.0

                if transparency in (3, 4):
                    transparency = 1

                cell = self.get_batch_cell(mesh["bounds"])

                if blended:
                    cell = id(mesh)

                key = (
                    cell,
                    texture,
                    color,
                    alpha,
                    opacity,
                    transparency,
                    threshold,
                    cull_mode,
                    blended,
                    emission_color,
                    emission_strength,
                    emission_texture,
                    normal_texture,
                    normal_scale,
                    metallic,
                    roughness,
                    metallic_roughness_texture,
                    occlusion_texture,
                    occlusion_strength,
                )

                if key not in batches:
                    batches[key] = []

                batches[key].append((vertices, mesh["bounds"]))

        return batches

    def load_world_batches(self, objects):
        batches = self.prepare_world_batches(objects)

        for key, meshes in batches.items():
            (
                _,
                texture,
                color,
                alpha,
                opacity,
                transparency,
                threshold,
                cull_mode,
                blended,
                emission_color,
                emission_strength,
                emission_texture,
                normal_texture,
                normal_scale,
                metallic,
                roughness,
                metallic_roughness_texture,
                occlusion_texture,
                occlusion_strength,
            ) = key

            vertices = np.concatenate([vertices for vertices, _ in meshes])

            minimum = np.min([bounds[0] for _, bounds in meshes], axis=0)
            maximum = np.max([bounds[1] for _, bounds in meshes], axis=0)

            vertex_array, vertex_buffer = self.create_geometry(vertices)

            self.world_meshes.append(
                {
                    "vertex_array": vertex_array,
                    "vertex_buffer": vertex_buffer,
                    "texture": texture,
                    "color": color,
                    "alpha": alpha,
                    "opacity": opacity,
                    "transparency": transparency,
                    "threshold": threshold,
                    "cull_mode": cull_mode,
                    "blended": blended,
                    "emission_color": emission_color,
                    "emission_strength": emission_strength,
                    "emission_texture": emission_texture,
                    "normal_texture": normal_texture,
                    "normal_scale": normal_scale,
                    "metallic": metallic,
                    "roughness": roughness,
                    "metallic_roughness_texture": metallic_roughness_texture,
                    "occlusion_texture": occlusion_texture,
                    "occlusion_strength": occlusion_strength,
                    "bounds": (minimum, maximum),
                    "center": tuple((minimum + maximum) * 0.5),
                    "lights": self.lighting.select_local((minimum, maximum)),
                }
            )

        if self.collider_debug is not None:
            from debug.diagnostics import report_world_batches

            report_world_batches(batches, self.world_meshes)

    def load_world(self, objects, fog, sky, lighting, lights, light_beams):
        for mesh in self.world_meshes:
            vertex_array = mesh["vertex_array"]
            vertex_buffer = mesh["vertex_buffer"]

            vertex_array.release()
            vertex_buffer.release()

        if self.occlusion is not None:
            self.occlusion.clear()

        self.world_meshes.clear()

        for texture in self.textures.values():
            texture.release()

        self.textures.clear()

        self.lighting.load(lights, light_beams)

        programs = (
            self.program,
            self.sprite_program,
            self.instanced_sprite_program,
            self.display.viewmodel_program,
            *self.blood.get_programs(),
        )

        for program in programs:
            self.lighting.configure_directional(program)

        self.load_world_batches(objects)
        self.blood.load_geometry(objects, self.lighting)

        self.configure_fog(fog)
        self.configure_lighting(lighting)

        if self.sky is not None:
            self.sky.release()
            self.sky = None

        if sky is not None:
            self.sky = Sky(
                self.context,
                self.sky_program,
                self.projection,
                sky,
            )

        else:
            self.sky = None

    def get_visible_meshes(self, camera_position):
        meshes = []

        for mesh in self.world_meshes:
            minimum, maximum = mesh["bounds"]

            if self.frustum.intersects_bounds(minimum, maximum):
                meshes.append(mesh)

        if cfg.RenderSettings.FRONT_TO_BACK:
            x, y, z = camera_position

            def distance_squared(mesh):
                mx, my, mz = mesh["center"]

                return (mx - x) ** 2 + (my - y) ** 2 + (mz - z) ** 2

            meshes.sort(key=distance_squared)

        return meshes

    def configure_culling(self, cull_mode):
        if cull_mode == 2:
            self.context.disable(moderngl.CULL_FACE)
            return

        self.context.enable(moderngl.CULL_FACE)
        self.context.front_face = "ccw"

        self.context.cull_face = "back" if cull_mode == 0 else "front"

    def render_geometry(self, meshes, blended=False):
        current_material = None
        current_texture = None
        current_emission_texture = None
        current_normal_texture = None
        current_metallic_roughness_texture = None
        current_occlusion_texture = None
        current_culling = None

        for mesh in meshes:
            texture = mesh["texture"]
            emission_texture = mesh["emission_texture"]
            normal_texture = mesh["normal_texture"]
            metallic_roughness_texture = mesh["metallic_roughness_texture"]
            occlusion_texture = mesh["occlusion_texture"]

            material = (
                tuple(mesh["color"]),
                texture is not None,
                mesh["alpha"],
                mesh["opacity"],
                mesh["transparency"],
                mesh["threshold"],
                mesh["emission_color"],
                mesh["emission_strength"],
                emission_texture is not None,
                normal_texture is not None,
                mesh["normal_scale"],
                mesh["metallic"],
                mesh["roughness"],
                metallic_roughness_texture is not None,
                occlusion_texture is not None,
                mesh["occlusion_strength"],
            )

            if material != current_material:
                self.program["albedo_color"].value = material[0]
                self.program["has_texture"].value = material[1]
                self.program["albedo_alpha"].value = material[2]
                self.program["object_opacity"].value = material[3]
                self.program["transparency"].value = material[4]
                self.program["alpha_scissor_threshold"].value = material[5]
                self.program["emission_color"].value = material[6]
                self.program["emission_strength"].value = material[7]
                self.program["has_emission_texture"].value = material[8]
                self.program["has_normal_texture"].value = material[9]
                self.program["normal_scale"].value = material[10]
                self.program["metallic"].value = material[11]
                self.program["roughness"].value = material[12]
                self.program["has_metallic_roughness_texture"].value = material[13]
                self.program["has_occlusion_texture"].value = material[14]
                self.program["occlusion_strength"].value = material[15]

                current_material = material

            if texture is not None and texture is not current_texture:
                texture.use(location=0)
                current_texture = texture

            if (
                emission_texture is not None
                and emission_texture is not current_emission_texture
            ):
                emission_texture.use(location=3)
                current_emission_texture = emission_texture

            if (
                normal_texture is not None
                and normal_texture is not current_normal_texture
            ):
                normal_texture.use(location=4)
                current_normal_texture = normal_texture

            if (
                metallic_roughness_texture is not None
                and metallic_roughness_texture is not current_metallic_roughness_texture
            ):
                metallic_roughness_texture.use(location=5)
                current_metallic_roughness_texture = metallic_roughness_texture

            if (
                occlusion_texture is not None
                and occlusion_texture is not current_occlusion_texture
            ):
                occlusion_texture.use(location=6)
                current_occlusion_texture = occlusion_texture

            cull_mode = mesh["cull_mode"]

            if cull_mode != current_culling:
                self.configure_culling(cull_mode)
                current_culling = cull_mode

            self.lighting.configure_local(
                self.program,
                mesh["lights"],
            )

            if self.occlusion is not None and not blended:
                self.occlusion.render(
                    mesh,
                    self.display.framebuffer,
                )
            else:
                mesh["vertex_array"].render(moderngl.TRIANGLES)

        self.context.disable(moderngl.CULL_FACE)

    def render_transparent_geometry(self, meshes, view):
        if not meshes:
            return

        def view_depth(mesh):
            return -np.dot(view[2, :3], mesh["center"])

        meshes.sort(key=view_depth, reverse=True)

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        self.display.framebuffer.depth_mask = False

        self.render_geometry(meshes, blended=True)

        self.display.framebuffer.depth_mask = True
        self.context.disable(moderngl.BLEND)

    def update_projection(self, aim_progress):
        multiplier = 1.0 - (1.0 - cfg.ADSSettings.FOV_MULTIPLIER) * aim_progress

        fov = cfg.RenderSettings.FOV * multiplier

        if fov == self.current_fov:
            return

        self.current_fov = fov

        width, height = cfg.DisplaySettings.INTERNAL_RESOLUTION
        aspect = width / height

        self.projection = perspective(
            fov,
            aspect,
            cfg.RenderSettings.NEAR_PLANE,
            cfg.RenderSettings.FAR_PLANE,
        )

    def screen_to_world(self, position, depth, camera_position, angle, pitch):
        width, height = cfg.DisplaySettings.VIEWMODEL_RESOLUTION

        x, y = position

        ndc_x = 2.0 * x / width - 1.0
        ndc_y = 1.0 - 2.0 * y / height

        camera_x = ndc_x * depth / self.projection[0, 0]
        camera_y = ndc_y * depth / self.projection[1, 1]

        camera_point = np.array(
            [camera_x, camera_y, -depth],
            dtype="f4",
        )

        view = view_matrix(camera_position, angle, pitch)

        rotation = view[:3, :3]

        world_point = rotation.T @ camera_point
        world_point += camera_position

        return tuple(float(value) for value in world_point)

    def update_viewmodel_lighting(self, camera_position, view):
        depth = cfg.ViewmodelSettings.LIGHT_DEPTH

        forward = -view[2, :3]

        position = np.array(camera_position)
        position += forward * depth

        lights = self.lighting.select_local((position, position))

        program = self.display.viewmodel_program

        program["viewmodel_position"].value = tuple(position)

        self.lighting.configure_local(program, lights)

    def render_world(self, camera_position, angle, pitch, entities, items):
        self.display.begin_scene()

        self.program["camera_position"].value = camera_position
        self.sprite_program["camera_position"].value = camera_position
        self.instanced_sprite_program["camera_position"].value = camera_position
        self.shadow.program["camera_position"].value = camera_position

        view = view_matrix(camera_position, angle, pitch)

        self.update_viewmodel_lighting(camera_position, view)

        self.frustum.update(self.projection, view)

        self.program["projection"].write(self.projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())

        self.context.clear(0.0, 0.0, 0.0)

        if self.sky is not None:
            self.sky.render(view)

        if self.occlusion is not None:
            self.occlusion.begin_frame(
                self.projection,
                view,
                camera_position,
            )

        visible_meshes = self.get_visible_meshes(camera_position)

        opaque_meshes = [mesh for mesh in visible_meshes if not mesh["blended"]]

        transparent_meshes = [mesh for mesh in visible_meshes if mesh["blended"]]

        self.render_geometry(opaque_meshes)

        self.blood.render(
            self.display.framebuffer,
            self.projection,
            view,
            camera_position,
            self.frustum,
        )

        for entity in entities:
            if entity.animation_state == "death":
                continue

            if entity.support_height is None:
                continue

            x, z = entity.position

            shadow_position = (x, entity.support_height, z)
            radius = cfg.RenderSettings.SHADOW_RADIUS

            if self.frustum.intersects_sphere(shadow_position, radius):
                self.render_shadow(shadow_position, view)

        self.lighting.render_beams(
            self.display.framebuffer,
            self.projection,
            view,
            camera_position,
            self.frustum,
        )

        self.render_transparent_geometry(transparent_meshes, view)

        if self.collider_debug is not None:
            self.collider_debug.render(
                self.projection,
                view,
                self.display.framebuffer,
            )

        self.display.begin_sprites()
        
        self.display.depth_buffer.use(location=1)

        self.sprite_program["projection"].write(self.projection.T.tobytes())
        self.sprite_program["view"].write(view.T.tobytes())

        self.sprite_min_light = None
        self.sprite_opacity = None

        for entity in entities:
            if not self.is_character_visible(entity):
                continue

            vertices, texture, muzzle_position = self.prepare_character(
                entity,
                camera_position,
            )

            self.render_sprite(vertices, texture)

            self.render_enemy_muzzle_flash(
                entity,
                muzzle_position,
                view,
            )

        for item in items:
            if item.collected:
                continue

            if not self.is_item_visible(item):
                continue

            vertices, texture = self.prepare_item(
                item,
                camera_position,
            )

            self.render_sprite(
                vertices,
                texture,
                cfg.ItemSettings.MIN_LIGHT,
            )

        self.blood.render_airborne(
            self.display.sprite_framebuffer,
            view,
            camera_position,
            self.render_sprite_instances,
            self.frustum,
        )

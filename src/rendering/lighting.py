import math

import moderngl
import numpy as np

from settings import RenderSettings, VolumetricSettings
from spatial_grid import SpatialGrid


class Lighting:
    def __init__(self, context, beam_program):
        self.context = context
        self.beam_program = beam_program

        self.directional = []
        self.local = []
        self.local_grid = None

        self.local_data_cache = {}
        self.program_light_cache = {}

        self.beam_meshes = []
        self.beam_opacity = 0.15

    def load(self, lights, beam_settings):
        self.directional.clear()
        self.local.clear()

        self.local_data_cache.clear()
        self.program_light_cache.clear()

        for light in lights:
            if not light.get("enabled", True):
                continue

            light = light.copy()
            light["color"] = np.array(light["color"]) / 255
            light["position"] = np.array(light["position"])

            direction = np.array(light["forward"])
            light["forward"] = direction / np.linalg.norm(direction)

            if light["light_type"] == "directional":
                self.directional.append(light)
            else:
                self.local.append(light)

        self.build_local_grid()
        self.load_beams(beam_settings)

    def build_local_grid(self):
        for light in self.local:
            position = light["position"]
            radius = light["range"]

            minimum = position - radius
            maximum = position + radius

            light["bounds"] = (minimum, maximum)

        self.local_grid = SpatialGrid(
            self.local,
            RenderSettings.LIGHT_GRID_CELL_SIZE,
        )

    def select_local(self, bounds):
        minimum, maximum = bounds

        nearby = self.local_grid.query(
            minimum[0],
            minimum[2],
            maximum[0],
            maximum[2],
        )

        candidates = []

        for light in nearby:
            position = light["position"]
            closest = np.clip(position, minimum, maximum)

            offset = position - closest
            distance_squared = np.dot(offset, offset)

            radius = light["range"]

            if distance_squared < radius * radius:
                candidates.append((distance_squared, light))

        candidates.sort(key=lambda entry: entry[0])

        limit = RenderSettings.MAX_LOCAL_LIGHTS

        return [light for _, light in candidates[:limit]]

    def configure_directional(self, program):
        direction = (0.0, -1.0, 0.0)
        color = (0.0, 0.0, 0.0)

        if self.directional:
            light = self.directional[0]
            direction = tuple(light["forward"])
            color = tuple(light["color"] * light["energy"])

        program["directional_direction"].value = direction
        program["directional_color"].value = color

    def prepare_local_data(self, lights):
        limit = RenderSettings.MAX_LOCAL_LIGHTS

        positions = np.zeros((limit, 4), dtype="f4")
        colors = np.zeros((limit, 4), dtype="f4")
        directions = np.zeros((limit, 4), dtype="f4")
        parameters = np.zeros((limit, 4), dtype="f4")

        for index, light in enumerate(lights):
            spot = light["light_type"] == "spot"

            positions[index, :3] = light["position"]
            positions[index, 3] = light["range"]

            colors[index, :3] = light["color"]
            colors[index, 3] = light["energy"]

            directions[index, :3] = light["forward"]
            directions[index, 3] = math.cos(math.radians(light.get("spot_angle", 45.0)))

            parameters[index] = (
                float(spot),
                light.get("attenuation", 1.0),
                light.get("spot_attenuation", 1.0),
                0.0,
            )

        return (
            positions.tobytes(),
            colors.tobytes(),
            directions.tobytes(),
            parameters.tobytes(),
        )

    def configure_local(self, program, lights):
        key = tuple(id(light) for light in lights)

        if self.program_light_cache.get(program) == key:
            return

        if key not in self.local_data_cache:
            self.local_data_cache[key] = self.prepare_local_data(lights)

        positions, colors, directions, parameters = self.local_data_cache[key]

        program["local_light_count"].value = len(lights)
        program["local_positions"].write(positions)
        program["local_colors"].write(colors)
        program["local_directions"].write(directions)
        program["local_parameters"].write(parameters)

        self.program_light_cache[program] = key

    def create_cone(self, light):
        origin = light["position"]
        direction = light["forward"]

        length = light["range"]
        angle = math.radians(light["spot_angle"])
        radius = math.tan(angle) * length

        reference = np.array([0, 1, 0], dtype="f4")

        if abs(np.dot(direction, reference)) > 0.99:
            reference = np.array([1, 0, 0], dtype="f4")

        right = np.cross(direction, reference)
        right /= np.linalg.norm(right)

        up = np.cross(direction, right)
        center = origin + direction * length

        segments = 32
        vertices = []

        for index in range(segments):
            a = math.tau * index / segments
            b = math.tau * (index + 1) / segments

            first = center + radius * (right * math.cos(a) + up * math.sin(a))

            second = center + radius * (right * math.cos(b) + up * math.sin(b))

            vertices.extend(
                [
                    (*origin, 0.0),
                    (*first, 1.0),
                    (*second, 1.0),
                ]
            )

        return np.array(vertices, dtype="f4")

    def load_beams(self, settings):
        self.release_beams()

        if not VolumetricSettings.ENABLED or not settings["enabled"]:
            return

        self.beam_opacity = settings["opacity"]

        for light in self.local:
            if light["light_type"] != "spot":
                continue

            vertices = self.create_cone(light)
            buffer = self.context.buffer(vertices.tobytes())

            vertex_array = self.context.vertex_array(
                self.beam_program,
                [(buffer, "3f 1f", "in_position", "in_progress")],
            )

            positions = vertices[:, :3]

            self.beam_meshes.append(
                {
                    "buffer": buffer,
                    "vertex_array": vertex_array,
                    "color": tuple(light["color"]),
                    "energy": light["energy"],
                    "origin": tuple(light["position"]),
                    "axis": tuple(light["forward"]),
                    "slope": math.tan(math.radians(light["spot_angle"])),
                    "bounds": (
                        positions.min(axis=0),
                        positions.max(axis=0),
                    ),
                }
            )

    def render_beams(
        self,
        framebuffer,
        scene_depth,
        projection,
        view,
        camera_position,
        frustum,
    ):
        if not self.beam_meshes:
            return

        program = self.beam_program

        program["projection"].write(projection.T.tobytes())
        program["view"].write(view.T.tobytes())
        program["camera_position"].value = camera_position

        framebuffer.use()
        
        scene_depth.use(location=1)
        
        program["scene_depth"].value = 1
        program["near_plane"].value = RenderSettings.NEAR_PLANE
        program["far_plane"].value = RenderSettings.FAR_PLANE
        program["soft_intersection"].value = VolumetricSettings.SOFT_INTERSECTION
        program["fog_power"].value = VolumetricSettings.FOG_POWER
        program["scattering_strength"].value = VolumetricSettings.SCATTERING_STRENGTH
        
        self.context.disable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE,
        )

        for mesh in self.beam_meshes:
            minimum, maximum = mesh["bounds"]

            if not frustum.intersects_bounds(minimum, maximum):
                continue

            program["beam_origin"].value = mesh["origin"]
            program["beam_axis"].value = mesh["axis"]
            program["beam_slope"].value = mesh["slope"]
            program["beam_color"].value = mesh["color"]
            program["beam_opacity"].value = self.beam_opacity * mesh["energy"]

            mesh["vertex_array"].render(moderngl.TRIANGLES)

        self.context.enable(moderngl.DEPTH_TEST)
        self.context.disable(moderngl.BLEND)

    def release_beams(self):
        for mesh in self.beam_meshes:
            mesh["vertex_array"].release()
            mesh["buffer"].release()

        self.beam_meshes.clear()

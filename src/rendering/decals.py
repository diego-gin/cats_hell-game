import math

import moderngl
import numpy as np

from spatial_grid import SpatialGrid
from settings import PhysicsSettings


class Decal:
    def __init__(self, context, program, texture):
        self.context = context
        self.program = program
        self.texture = texture

        self.lighting = None
        self.frustum = None

        self.geometry = []
        self.geometry_grid = None
        self.geometry_cache = {}

        self.instance_buffer = context.buffer(
            reserve=7 * 4,
            dynamic=True,
        )

        self.program["decal_texture"].value = 0
        self.program["particle_texture"].value = 2
        self.program["step_height"].value = PhysicsSettings.STEP_HEIGHT

    def load_geometry(self, objects, lighting):
        self.release_geometry()

        self.lighting = lighting

        maximum_angle = math.radians(PhysicsSettings.MAX_SLOPE_ANGLE)

        minimum_normal = math.cos(maximum_angle)

        for obj in objects:
            if obj["type"] not in ("floor", "block"):
                continue

            for mesh in obj.get("meshes", []):
                triangles = mesh["vertices"][mesh["faces"]]

                edge_a = triangles[:, 1] - triangles[:, 0]
                edge_b = triangles[:, 2] - triangles[:, 0]

                normals = np.cross(edge_a, edge_b)
                lengths = np.linalg.norm(normals, axis=1)

                valid = lengths > 0.000001

                walkable = valid & (normals[:, 1] >= lengths * minimum_normal)

                positions = triangles[walkable]

                if positions.size == 0:
                    continue

                positions = positions.reshape(-1, 3)
                positions = positions.astype("f4")

                buffer = self.context.buffer(positions.tobytes())

                vertex_array = self.context.vertex_array(
                    self.program,
                    [
                        (
                            buffer,
                            "3f",
                            "in_position",
                        ),
                        (
                            self.instance_buffer,
                            "3f 1f 1f 1f 1f /i",
                            "instance_position",
                            "instance_radius",
                            "instance_opacity",
                            "instance_depth",
                            "instance_layer",
                        ),
                    ],
                )

                bounds = (
                    positions.min(axis=0),
                    positions.max(axis=0),
                )

                self.geometry.append(
                    {
                        "vertex_array": vertex_array,
                        "buffer": buffer,
                        "bounds": bounds,
                        "lights": lighting.select_local(bounds),
                    }
                )

        self.geometry_grid = SpatialGrid(
            self.geometry,
            PhysicsSettings.GRID_CELL_SIZE,
        )

    def release_geometry(self):
        for mesh in self.geometry:
            mesh["vertex_array"].release()
            mesh["buffer"].release()

        self.geometry.clear()
        self.geometry_grid = None
        self.geometry_cache.clear()

    def get_geometry(self, position, radius):
        x, _, z = position

        minimum_x = x - radius
        minimum_z = z - radius

        maximum_x = x + radius
        maximum_z = z + radius

        grid = self.geometry_grid
        size = grid.cell_size

        key = (
            math.floor(minimum_x / size),
            math.floor(minimum_z / size),
            math.floor(maximum_x / size),
            math.floor(maximum_z / size),
        )

        if key not in self.geometry_cache:
            self.geometry_cache[key] = grid.query(
                minimum_x,
                minimum_z,
                maximum_x,
                maximum_z,
            )

        return self.geometry_cache[key]

    def configure_camera(self, projection, view, camera_position, frustum):
        self.frustum = frustum

        self.program["projection"].write(projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())
        self.program["camera_position"].value = camera_position

    def get_bounds(self, position, radius, projection_depth):
        x, y, z = position

        minimum = (
            x - radius,
            y - PhysicsSettings.STEP_HEIGHT - 0.0001,
            z - radius,
        )

        maximum = (
            x + radius,
            y + projection_depth,
            z + radius,
        )

        return minimum, maximum

    def get_candidates(self, position, radius, projection_depth):
        if self.geometry_grid is None:
            return []

        minimum, maximum = self.get_bounds(
            position,
            radius,
            projection_depth,
        )

        if not self.frustum.intersects_bounds(minimum, maximum):
            return []

        candidates = []

        for mesh in self.get_geometry(position, radius):
            mesh_min, mesh_max = mesh["bounds"]

            if (
                maximum[0] < mesh_min[0]
                or minimum[0] > mesh_max[0]
                or maximum[1] < mesh_min[1]
                or minimum[1] > mesh_max[1]
                or maximum[2] < mesh_min[2]
                or minimum[2] > mesh_max[2]
            ):
                continue

            candidates.append(mesh)

        return candidates

    def render(self, decals, texture_array):
        self.texture.use(location=0)

        if texture_array is not None:
            texture_array.use(location=2)

        current_mesh = None
        instances = []

        for position, radius, opacity, depth, layer in decals:
            candidates = self.get_candidates(
                position,
                radius,
                depth,
            )

            instance = (
                *position,
                radius,
                opacity,
                depth,
                layer,
            )

            for mesh in candidates:
                if mesh is not current_mesh:
                    if instances:
                        self.draw_instances(current_mesh, instances)

                    current_mesh = mesh
                    instances = []

                instances.append(instance)

        if instances:
            self.draw_instances(current_mesh, instances)

    def draw_instances(self, mesh, instances):
        data = np.asarray(instances, dtype="f4")

        capacity = max(self.instance_buffer.size, data.nbytes)

        self.instance_buffer.orphan(capacity)
        self.instance_buffer.write(data)

        self.lighting.configure_local(
            self.program,
            mesh["lights"],
        )

        mesh["vertex_array"].render(
            mode=moderngl.TRIANGLES,
            instances=len(instances),
        )

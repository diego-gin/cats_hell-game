import moderngl
import numpy as np

from settings import RenderSettings


class OcclusionCulling:
    def __init__(self, context, program):
        self.context = context
        self.program = program

        self.queries = {}
        self.query_count = 0

        self.create_geometry()

    def create_geometry(self):
        corners = np.array(
            [
                (0, 0, 0),
                (1, 0, 0),
                (1, 1, 0),
                (0, 1, 0),
                (0, 0, 1),
                (1, 0, 1),
                (1, 1, 1),
                (0, 1, 1),
            ],
            dtype="f4",
        )

        indices = [
            0,
            2,
            1,
            0,
            3,
            2,
            4,
            5,
            6,
            4,
            6,
            7,
            0,
            4,
            7,
            0,
            7,
            3,
            1,
            2,
            6,
            1,
            6,
            5,
            0,
            1,
            5,
            0,
            5,
            4,
            3,
            7,
            6,
            3,
            6,
            2,
        ]

        vertices = corners[indices]

        self.vertex_buffer = self.context.buffer(vertices.tobytes())

        self.vertex_array = self.context.vertex_array(
            self.program,
            [
                (
                    self.vertex_buffer,
                    "3f",
                    "in_position",
                ),
            ],
        )

    def begin_frame(self, projection, view, camera_position):
        self.query_count = 0

        self.camera_position = np.asarray(
            camera_position,
            dtype="f4",
        )

        self.view_depth = view[2, :3]
        self.view_offset = view[2, 3]

        self.program["projection"].write(projection.T.tobytes())

        self.program["view"].write(view.T.tobytes())

    def can_query(self, minimum, maximum):
        if self.query_count >= RenderSettings.OCCLUSION_MAX_QUERIES:
            return False

        closest = np.clip(
            self.camera_position,
            minimum,
            maximum,
        )

        offset = self.camera_position - closest
        distance_squared = np.dot(offset, offset)

        min_distance = RenderSettings.OCCLUSION_MIN_DISTANCE

        if distance_squared < min_distance**2:
            return False

        center = (minimum + maximum) * 0.5
        extent = (maximum - minimum) * 0.5

        depth = -(np.dot(self.view_depth, center) + self.view_offset)

        depth_extent = np.dot(
            np.abs(self.view_depth),
            extent,
        )

        nearest_depth = depth - depth_extent

        return nearest_depth > RenderSettings.NEAR_PLANE

    def get_query(self, mesh):
        key = id(mesh)

        if key not in self.queries:
            self.queries[key] = self.context.query(
                any_samples=True,
            )

        return self.queries[key]

    def render(self, mesh, framebuffer):
        minimum, maximum = mesh["bounds"]

        padding = RenderSettings.OCCLUSION_BOUNDS_PADDING

        minimum = minimum - padding
        maximum = maximum + padding

        vertex_array = mesh["vertex_array"]

        if not self.can_query(minimum, maximum):
            vertex_array.render(moderngl.TRIANGLES)
            return

        query = self.get_query(mesh)

        self.program["bounds_min"].value = tuple(minimum)
        self.program["bounds_max"].value = tuple(maximum)

        color_mask = framebuffer.color_mask
        depth_mask = framebuffer.depth_mask

        framebuffer.color_mask = (False, False, False, False)

        framebuffer.depth_mask = False

        cull_mode = mesh["cull_mode"]

        self.context.disable(moderngl.CULL_FACE)

        try:
            with query:
                self.vertex_array.render(moderngl.TRIANGLES)
        finally:
            framebuffer.color_mask = color_mask
            framebuffer.depth_mask = depth_mask

            if cull_mode != 2:
                self.context.enable(moderngl.CULL_FACE)

        self.query_count += 1

        with query.crender:
            vertex_array.render(moderngl.TRIANGLES)

    def clear(self):
        self.queries.clear()

    def release(self):
        self.clear()

        self.vertex_array.release()
        self.vertex_buffer.release()
        self.program.release()

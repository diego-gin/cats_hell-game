from pathlib import Path

import moderngl
import numpy as np


class ColliderDebug:
    COLORS = {
        "convex": (1.0, 0.2, 0.8),
        "trimesh": (1.0, 0.2, 0.8),
        "box": (0.2, 0.8, 1.0),
    }

    def __init__(self, context):
        self.context = context
        directory = Path(__file__).parent / "shaders"
        self.program = context.program(
            vertex_shader=(directory / "collider_debug.vert").read_text(),
            fragment_shader=(directory / "collider_debug.frag").read_text(),
        )

        self.enabled = False
        self.buffer = None
        self.vertex_array = None

    def release(self):
        if self.vertex_array is not None:
            self.vertex_array.release()
            self.vertex_array = None

        if self.buffer is not None:
            self.buffer.release()
            self.buffer = None

    def add_collider_surfaces(self, vertices, collider):
        color = self.COLORS.get(collider.get("type"), self.COLORS["convex"])
        edges = set()

        for face in collider["faces"]:
            for index in range(len(face)):
                start = tuple(face[index])
                end = tuple(face[(index + 1) % len(face)])

                edge = tuple(sorted((start, end)))
                edges.add(edge)

        for start, end in edges:
            vertices.append((*start, *color))
            vertices.append((*end, *color))

    def load(self, colliders):
        self.release()

        vertices = []

        for collider in colliders:
            if "faces" in collider:
                self.add_collider_surfaces(vertices, collider)

        if not vertices:
            return

        print(f"[Collider Debug] Vertices: {len(vertices):,}", flush=True)
        data = np.asarray(vertices, dtype="f4")

        print(f"[Collider Debug] Buffer: {data.nbytes / 1024**2:.2f} MB", flush=True)
        print(f"[Collider Debug] Finite: {np.isfinite(data).all()}", flush=True)

        self.buffer = self.context.buffer(data.tobytes())

        self.vertex_array = self.context.vertex_array(
            self.program,
            [
                (
                    self.buffer,
                    "3f 3f",
                    "in_position",
                    "in_color",
                ),
            ],
        )

    def render(self, projection, view, framebuffer):
        if not self.enabled or self.vertex_array is None:
            return

        self.program["projection"].write(projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())

        self.vertex_array.render(moderngl.LINES)

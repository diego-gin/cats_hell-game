
import moderngl
import numpy as np

from settings import RenderSettings


class Shadow:
    def __init__(self, context, program):
        self.program = program

        vertices = np.array([
            (-1.0, -1.0),
            ( 1.0, -1.0),
            ( 1.0,  1.0),

            (-1.0, -1.0),
            ( 1.0,  1.0),
            (-1.0,  1.0),
        ], dtype="f4")

        self.vertex_buffer = context.buffer(
            vertices.tobytes()
        )

        self.vertex_array = context.vertex_array(
            program,
            [
                (
                    self.vertex_buffer,
                    "2f",
                    "in_position",
                ),
            ],
        )

        self.program["softness"].value = (
            RenderSettings.SHADOW_SOFTNESS
        )


    def render(self, position, radius, opacity, projection, view):
        x, y, z = position

        shadow_z = z + RenderSettings.SHADOW_OFFSET

        self.program["position"].value = (x, y, shadow_z)
        self.program["radius"].value = radius
        self.program["opacity"].value = opacity

        self.program["projection"].write(
            projection.T.tobytes()
        )

        self.program["view"].write(
            view.T.tobytes()
        )

        self.vertex_array.render(moderngl.TRIANGLES)

import moderngl

from settings import PhysicsSettings


class Decal:
    def __init__(self, context, program, texture):
        self.context = context
        self.program = program
        self.texture = texture

        self.vertex_arrays = []

        self.program["decal_texture"].value = 0
        self.program["step_height"].value = PhysicsSettings.STEP_HEIGHT


    def load_geometry(self, geometry):
        for name in ("floor", "roof"):
            vertices = geometry[name]

            if vertices.size == 0:
                continue

            positions = vertices[:, :3].copy()

            buffer = self.context.buffer(positions.tobytes())

            vertex_array = self.context.vertex_array(
                self.program,
                [(buffer, "3f", "in_position")],
            )

            self.vertex_arrays.append(vertex_array)


    def render(self, position, radius, projection, view):
        self.program["decal_position"].value = position
        self.program["radius"].value = radius

        self.program["projection"].write(projection.T.tobytes())
        self.program["view"].write(view.T.tobytes())

        self.texture.use(location=0)

        for vertex_array in self.vertex_arrays:
            vertex_array.render(moderngl.TRIANGLES)
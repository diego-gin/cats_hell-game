
import numpy as np

import json, math, moderngl
from pathlib import Path

from .textures import load_texture


def load_sky_settings():
    root = Path(__file__).resolve().parents[2]
    path = root / "data" / "sky.json"

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def load_sky_texture(context, settings):
    root = Path(__file__).resolve().parents[2]
    directory = root / "assets" / "textures"

    path = directory / settings["texture"]

    texture = load_texture(context, path)

    texture.repeat_x = True
    texture.repeat_y = False

    texture.filter = (
        moderngl.NEAREST,
        moderngl.NEAREST,
    )

    return texture

class Sky:
    def __init__(self, context, program, projection, name):
        self.context = context
        self.program = program

        settings = load_sky_settings()[name]

        self.texture = load_sky_texture(context, settings)
        self.rotation = math.radians(settings["rotation"])

        inverse_projection = np.linalg.inv(projection)

        self.program["inverse_projection"].write(
            inverse_projection.T.tobytes()
        )

        self.program["sky_rotation"].value = self.rotation
        self.program["sky_texture"].value = 0

        self.create_geometry()


    def create_geometry(self):
        vertices = np.array([
            [-1, -1],
            [ 1, -1],
            [ 1,  1],
            [-1, -1],
            [ 1,  1],
            [-1,  1],
        ], dtype="f4")

        self.vertex_buffer = self.context.buffer(
            vertices.tobytes()
        )

        self.vertex_array = self.context.vertex_array(
            self.program,
            [(self.vertex_buffer, "2f", "in_position")]
        )


    def render(self, view):
        view_rotation = view[:3, :3]
        inverse_view = view_rotation.T

        self.program["inverse_view"].write(
            inverse_view.T.tobytes()
        )

        self.texture.use(location=0)

        self.context.disable(moderngl.DEPTH_TEST)

        self.vertex_array.render(moderngl.TRIANGLES)

        self.context.enable(moderngl.DEPTH_TEST)
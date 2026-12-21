import numpy as np


def create_mesh_geometry(mesh):
    vertices = mesh["vertices"]
    faces = mesh["faces"]
    uv = mesh["uv"]

    if uv is None:
        uv = np.zeros((len(vertices), 2), dtype="f4")

    vertex_data = np.column_stack((vertices, uv))

    triangles = vertex_data[faces]

    return triangles.reshape(-1, 5).astype("f4")

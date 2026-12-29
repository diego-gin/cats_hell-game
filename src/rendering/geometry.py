import math

import settings as cfg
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


def get_batch_cell(bounds):
    minimum, maximum = bounds
    center = (minimum + maximum) * 0.5

    size = cfg.RenderSettings.BATCH_CELL_SIZE

    x = math.floor(center[0] / size)
    z = math.floor(center[2] / size)

    return x, z


def prepare_world_batches(objects, get_world_texture):
    batches = {}

    for obj in objects:
        for mesh in obj.get("meshes", []):
            vertices = create_mesh_geometry(mesh)

            if vertices.size == 0:
                continue

            material = mesh["material"]

            texture = get_world_texture(material.get("texture"))
            color = tuple(value / 255 for value in material["albedo_color"])

            alpha = material["alpha"]
            opacity = 1.0 - material["object_transparency"]
            transparency = material["transparency"]
            threshold = material["alpha_scissor_threshold"]
            cull_mode = material["cull_mode"]

            emission_color = tuple(material["emission_color"])
            emission_strength = material["emission_strength"]
            emission_texture = get_world_texture(material["emission_texture"])

            normal_texture = get_world_texture(material["normal_texture"])
            normal_scale = material["normal_scale"]

            metallic = material["metallic"]
            roughness = material["roughness"]
            metallic_roughness_texture = get_world_texture(
                material["metallic_roughness_texture"]
            )
            occlusion_texture = get_world_texture(material["occlusion_texture"])
            occlusion_strength = material["occlusion_strength"]

            blended = transparency in (1, 3, 4) or opacity < 1.0

            if transparency in (3, 4):
                transparency = 1

            cell = get_batch_cell(mesh["bounds"])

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

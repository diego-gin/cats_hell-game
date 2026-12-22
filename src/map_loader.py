import json
import math
import struct
import trimesh

from settings import ROOT_DIR

PROJECT_DIR = ROOT_DIR
MAPS_DIR = PROJECT_DIR / "data" / "maps"


def load_map_list():
    path = PROJECT_DIR / "data" / "maps.json"

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    return data["maps"]


def load_map_settings(map_id):
    path = MAPS_DIR / map_id / "settings.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def load_data(directory):
    path = directory / "map.json"

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    if data["schema_version"] != 3:
        raise ValueError("Unsupported map schema")

    if data["coordinate_system"] != "godot_y_up":
        raise ValueError("Invalid coordinate system")

    return data


def load_glb_materials(path):
    with path.open("rb") as file:
        file.seek(12)

        length, chunk_type = struct.unpack("<II", file.read(8))

        if chunk_type != 0x4E4F534A:
            raise ValueError("Invalid GLB JSON chunk")

        data = json.loads(file.read(length))

    materials = data.get("materials", [])
    meshes = data.get("meshes", [])

    result = {}

    for node in data.get("nodes", []):
        if "mesh" not in node:
            continue

        mesh = meshes[node["mesh"]]
        primitives = mesh["primitives"]

        if len(primitives) != 1:
            continue

        index = primitives[0].get("material")

        if index is not None:
            result[node["name"]] = materials[index]

    return result


def load_material(mesh, surface, glb_material):
    material = getattr(mesh.visual, "material", None)

    color = (255, 255, 255, 255)
    color_factor = getattr(material, "baseColorFactor", None)

    if color_factor is not None:
        color = tuple(int(value) for value in color_factor)

    metallic = getattr(material, "metallicFactor", None)
    roughness = getattr(material, "roughnessFactor", None)
    emission = getattr(material, "emissiveFactor", None)

    extensions = glb_material.get("extensions", {})
    emission_settings = extensions.get("KHR_materials_emissive_strength", {})

    normal_settings = glb_material.get("normalTexture", {})
    occlusion_settings = glb_material.get("occlusionTexture", {})

    return {
        "albedo_color": color[:3],
        "alpha": color[3] / 255.0,
        "texture": getattr(material, "baseColorTexture", None),
        "metallic": 1.0 if metallic is None else float(metallic),
        "roughness": 1.0 if roughness is None else float(roughness),
        "metallic_roughness_texture": getattr(
            material, "metallicRoughnessTexture", None
        ),
        "emission_color": (
            tuple(float(value) for value in emission)
            if emission is not None
            else (0.0, 0.0, 0.0)
        ),
        "emission_strength": emission_settings.get("emissiveStrength", 1.0),
        "emission_texture": getattr(material, "emissiveTexture", None),
        "normal_texture": getattr(material, "normalTexture", None),
        "normal_scale": normal_settings.get("scale", 1.0),
        "occlusion_texture": getattr(material, "occlusionTexture", None),
        "occlusion_strength": occlusion_settings.get("strength", 1.0),
        "transparency": surface.get("transparency", 0),
        "object_transparency": surface.get("object_transparency", 0.0),
        "alpha_scissor_threshold": surface.get("alpha_scissor_threshold", 0.5),
        "cull_mode": surface.get("cull_mode", 0),
    }


def load_mesh(
    scene,
    node_name,
    children,
    geometry_nodes,
    surface,
    glb_material,
):
    meshes = []
    nodes = [node_name]

    while nodes:
        current = nodes.pop()

        nodes.extend(children.get(current, []))

        if current not in geometry_nodes:
            continue

        transform, geometry_name = scene.graph[current]

        mesh = scene.geometry[geometry_name].copy()
        mesh.apply_transform(transform)

        meshes.append(
            {
                "vertices": mesh.vertices,
                "faces": mesh.faces,
                "uv": getattr(mesh.visual, "uv", None),
                "bounds": mesh.bounds,
                "material": load_material(mesh, surface, glb_material),
            }
        )

    if not meshes:
        raise ValueError(f"Mesh not found: {node_name}")

    return meshes


def load_object(
    record,
    scene,
    children,
    geometry_nodes,
    glb_materials,
):
    obj = record.copy()

    x, _, z = record["forward"]

    obj["position"] = tuple(record["position"])
    obj["angle"] = math.atan2(-x, -z)

    if "mesh_nodes" in record:
        meshes = []
        surfaces = record.get("surfaces", {})

        for node_name in record["mesh_nodes"]:
            surface = surfaces.get(node_name, {})
            glb_material = glb_materials.get(node_name, {})

            surface_meshes = load_mesh(
                scene,
                node_name,
                children,
                geometry_nodes,
                surface,
                glb_material,
            )

            meshes.extend(surface_meshes)

        obj["meshes"] = meshes

    return obj


def load_map(map_id):
    directory = MAPS_DIR / map_id

    data = load_data(directory)
    settings = load_map_settings(map_id)

    geometry_path = directory / data["geometry"]
    scene = trimesh.load_scene(geometry_path, process=False)
    glb_materials = load_glb_materials(geometry_path)

    children = scene.graph.transforms.children
    geometry_nodes = set(scene.graph.nodes_geometry)

    objects = []

    for record in data["objects"]:
        obj = load_object(
            record,
            scene,
            children,
            geometry_nodes,
            glb_materials,
        )

        objects.append(obj)

    return {
        "id": data["id"],
        "name": settings["name"],
        "directory": directory,
        "environment": data["environment"],
        "settings": settings,
        "objects": objects,
    }

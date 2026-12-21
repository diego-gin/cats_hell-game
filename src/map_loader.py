import json
import math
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


def load_material(mesh):
    material = getattr(mesh.visual, "material", None)

    color = (255, 255, 255)
    image = None

    if material is not None:
        color_factor = getattr(material, "baseColorFactor", None)

        if color_factor is not None:
            color = tuple(int(value) for value in color_factor[:3])

        image = getattr(material, "baseColorTexture", None)

    name = getattr(material, "name", "") or ""
    triplanar = name.startswith("TRIPLANAR_")

    return {
        "albedo_color": color,
        "texture": image,
        "triplanar": triplanar,
        "triplanar_scale": 1.0,
    }


def load_mesh(scene, node_name, children, geometry_nodes):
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
                "material": load_material(mesh),
            }
        )

    if not meshes:
        raise ValueError(f"Mesh not found: {node_name}")

    return meshes


def load_object(record, scene, children, geometry_nodes):
    obj = record.copy()

    x, _, z = record["forward"]

    obj["position"] = tuple(record["position"])
    obj["angle"] = math.atan2(-x, -z)

    if "mesh_nodes" in record:
        meshes = []

        for node_name in record["mesh_nodes"]:
            surface_meshes = load_mesh(
                scene,
                node_name,
                children,
                geometry_nodes,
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

    children = scene.graph.transforms.children
    geometry_nodes = set(scene.graph.nodes_geometry)

    objects = []

    for record in data["objects"]:
        obj = load_object(
            record,
            scene,
            children,
            geometry_nodes,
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

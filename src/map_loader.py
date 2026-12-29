import json
import math
from glb_loader import GLBLoader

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


def load_object(record, loader):
    obj = record.copy()
    x, _, z = record["forward"]
    
    obj["position"] = tuple(record["position"])
    obj["angle"] = math.atan2(-x, -z)

    if "mesh_nodes" in record:
        meshes = []
        surfaces = record.get("surfaces", {})
        for node_name in record["mesh_nodes"]:
            meshes.extend(loader.load_mesh(node_name, surfaces.get(node_name, {})))
        obj["meshes"] = meshes

    return obj


def load_map(map_id):
    directory = MAPS_DIR / map_id

    data = load_data(directory)
    settings = load_map_settings(map_id)

    geometry_path = directory / data["geometry"]
    loader = GLBLoader(geometry_path)
    objects = [load_object(record, loader) for record in data["objects"]]

    return {
        "id": data["id"],
        "name": settings["name"],
        "directory": directory,
        "environment": data["environment"],
        "settings": settings,
        "objects": objects,
    }

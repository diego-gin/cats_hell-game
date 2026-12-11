
import json

from pathlib import Path


def load_map(name):
    root = Path(__file__).resolve().parent.parent
    directory = root / "data" / "maps"

    path = directory / f"{name}.json"

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_properties(data):
    properties = {}

    for property_data in data.get("properties", []):
        name = property_data["name"]
        value = property_data["value"]

        properties[name] = value

    return properties


def parse_color(value):
    hexadecimal = value.lstrip("#")

    if len(hexadecimal) == 8:
        hexadecimal = hexadecimal[2:]

    if len(hexadecimal) != 6:
        raise ValueError(f"Invalid color: {value}")

    red = int(hexadecimal[0:2], 16)
    green = int(hexadecimal[2:4], 16)
    blue = int(hexadecimal[4:6], 16)

    return red, green, blue


def parse_fog(properties):
    return {
        "enabled": properties["fog_enabled"],
        "color": parse_color(properties["fog_color"]),
        "start": properties["fog_start"],
        "end": properties["fog_end"],
        "intensity": properties["fog_intensity"],
    }


def parse_lighting(properties):
    return {
        "luminosity": properties["luminosity"],
        "light_color": parse_color(properties["light_color"]),
    }


def load_map_data(name):
    data = load_map(name)
    properties = get_properties(data)

    return {
        "width": data["width"],
        "height": data["height"],
        "sky": properties["sky"],
        "fog": parse_fog(properties),
        "lighting": parse_lighting(properties),
    }
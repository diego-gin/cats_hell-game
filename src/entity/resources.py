
from pathlib import Path

from .animation import (
    load_animation,
    load_character_settings,
    load_animation_settings,
    calculate_base_scale,
    calculate_render_scale,
    calculate_ground_offsets,
)


def load_character_resources(name):
    settings = load_character_settings()
    animations = load_animation_settings()

    character = settings["characters"][name]
    animation_settings = animations[name]

    directory = (
        Path(__file__).resolve().parents[2]
        / "assets"
        / "sprites"
    )

    if name == "cat":
        directory = directory / "player"
        global_scale = 1.0
    else:
        directory = directory / "enemies" / name
        global_scale = settings["enemy_scale"]

    resources = {}

    for animation_name, config in animation_settings.items():
        animation = load_animation(
            directory / f"{animation_name}.json"
        )

        resources[animation_name] = {
            "data": animation,
            "settings": config,
            "texture_path": directory / f"{animation_name}.png",
        }

    reference_name = character["reference_animation"]
    reference_animation = resources[reference_name]["data"]

    base_scale = calculate_base_scale(
        character["height"],
        reference_animation,
    )

    for resource in resources.values():
        animation_scale = resource["settings"].get(
            "scale_multiplier", 1.0
        )

        resource["scale"] = calculate_render_scale(
            base_scale,
            animation_scale,
            global_scale,
        )

        ground_offsets = {}

        if resource["settings"].get("ground_anchor", True):
            reference = resource["settings"].get(
                "ground_reference", "maximum"
            )

            ground_offsets = calculate_ground_offsets(
                resource["data"],
                resource["scale"],
                reference,
            )

        resource["ground_offsets"] = ground_offsets

    return {
        "radius": character.get("radius", 0.0) * global_scale,
        "speed": character.get("speed", 0.0),
        "attack_type": character.get("attack_type"),
        "attack_damage": character.get("attack_damage"),
        "health": character.get("health"),
        "attack_accuracy": character.get("attack_accuracy"),
        "attack_rate": character.get("attack_rate"),
        "offset_z": character.get("offset_z", 0.0),
        "animations": resources,
        "height": character["height"] * global_scale,
        "animation_map": character["animations"],
    }
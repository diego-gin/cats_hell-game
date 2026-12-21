import json
import math
from pathlib import Path

from settings import ROOT_DIR
from settings import AnimationSettings, EnemySettings


def prepare_frame(properties, atlas_size):
    frame = properties["frame"]
    source = properties["sourceSize"]
    offset = properties["spriteSourceSize"]

    atlas_width, atlas_height = atlas_size

    x = frame["x"]
    y = frame["y"]
    width = frame["w"]
    height = frame["h"]

    u_min = x / atlas_width
    u_max = (x + width) / atlas_width

    v_min = 1.0 - (y + height) / atlas_height
    v_max = 1.0 - y / atlas_height

    source_width = source["w"]
    source_height = source["h"]

    left = offset["x"] / source_width
    right = (offset["x"] + offset["w"]) / source_width

    top = offset["y"] / source_height
    bottom = (offset["y"] + offset["h"]) / source_height

    return {
        "uv": (u_min, v_min, u_max, v_max),
        "bounds": (left, top, right, bottom),
    }


def load_animation(path, directional=True):
    path = Path(path)

    with path.open(encoding="utf-8") as file:
        data = json.load(file)

    size = data["meta"]["size"]
    atlas_size = (size["w"], size["h"])

    directions = {}

    for name, properties in data["frames"].items():
        if not directional:
            direction = "default"
            frame_number = int(name.rsplit("_", 1)[-1])

        else:
            parts = name.rsplit("_", 2)

            if parts[-1].isdigit():
                _, direction, frame_number = parts
                frame_number = int(frame_number)
            else:
                direction = parts[-1]
                frame_number = 0

        frame = prepare_frame(properties, atlas_size)

        if direction not in directions:
            directions[direction] = {}

        directions[direction][frame_number] = frame

    for direction, frames in directions.items():
        directions[direction] = [frames[number] for number in sorted(frames)]

    return {
        "size": atlas_size,
        "directions": directions,
    }


def load_character_settings():
    directory = ROOT_DIR
    path = directory / "data" / "characters.json"

    with path.open(encoding="utf-8") as file:
        settings = json.load(file)

    settings["enemy_scale"] = EnemySettings.SCALE

    return settings


def load_animation_settings():
    directory = ROOT_DIR
    path = directory / "data" / "animations.json"

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def get_reference_height(animation):
    directions = animation["directions"]

    if "default" in directions:
        frames = directions["default"]
    else:
        frames = directions["S"]

    heights = []

    for frame in frames:
        _, top, _, bottom = frame["bounds"]

        height = bottom - top

        heights.append(height)

    return max(heights)


def calculate_ground_offsets(animation, scale, reference):
    ground_offsets = {}

    for direction, frames in animation["directions"].items():
        if reference == "last":
            _, _, _, maximum_bottom = frames[-1]["bounds"]
        else:
            maximum_bottom = 0.0

            for frame in frames:
                _, _, _, bottom = frame["bounds"]

                maximum_bottom = max(maximum_bottom, bottom)

        ground_margin = 1.0 - maximum_bottom
        ground_offset = -ground_margin * scale

        ground_offsets[direction] = ground_offset

    return ground_offsets


def calculate_base_scale(height, reference_animation):
    reference_height = get_reference_height(reference_animation)

    return height / reference_height


def calculate_render_scale(base_scale, animation_scale, global_scale):
    return base_scale * animation_scale * global_scale


def get_animation_direction(position, angle, camera_position):
    x, _, z = position
    camera_x, _, camera_z = camera_position

    dx = camera_x - x
    dz = camera_z - z

    observer_angle = math.atan2(-dx, -dz)

    relative_angle = angle - observer_angle
    relative_angle %= math.tau

    directions = (
        "S",
        "SE",
        "E",
        "NE",
        "N",
        "NW",
        "W",
        "SW",
    )

    sector = math.tau / len(directions)

    index = int((relative_angle + sector / 2) / sector)
    index %= len(directions)

    return directions[index]


class Animation:
    def __init__(self, data, settings):
        self.directions = data["directions"]

        self.fps = settings.get("fps", AnimationSettings.FPS)

        self.loop = settings.get("loop", True)

        self.sound_frames = settings.get("sound_frames", {})

        reference_direction = next(iter(self.directions))

        self.frame_count = len(self.directions[reference_direction])

        self.reset()

    def reset(self):
        self.elapsed_time = 0.0

        self.frame_index = 0

        self.finished = False

        self.previous_frame = -1

        self.pivot_displacement = None

    def get_sound_events(self, current_frame):
        events = []

        if not self.sound_frames:
            return events

        if not self.loop:
            current_frame = min(current_frame, self.frame_count - 1)

        for frame in range(self.previous_frame + 1, current_frame + 1):
            frame_index = frame % self.frame_count

            for effect_name, frames in self.sound_frames.items():
                if frame_index in frames:
                    events.append(effect_name)

        return events

    def update(self, dt):
        if self.finished:
            return []

        self.elapsed_time += dt

        frame_index = int(self.elapsed_time * self.fps)

        events = self.get_sound_events(frame_index)

        self.previous_frame = frame_index

        if self.loop:
            self.frame_index = frame_index % self.frame_count

        elif frame_index >= self.frame_count:
            self.frame_index = self.frame_count - 1
            self.finished = True

        else:
            self.frame_index = frame_index

        return events

    def get_frame(self, direction="default"):
        return self.directions[direction][self.frame_index]

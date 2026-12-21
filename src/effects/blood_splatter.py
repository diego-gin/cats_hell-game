import math
import random

from settings import ROOT_DIR
import moderngl
import pygame

from settings import BloodSettings


def create_blood_texture(context, image):
    data = pygame.image.tobytes(image, "RGBA", True)

    texture = context.texture(
        image.get_size(),
        4,
        data,
    )

    texture.filter = (
        moderngl.NEAREST,
        moderngl.NEAREST,
    )

    texture.repeat_x = False
    texture.repeat_y = False

    return texture


class BloodSplatter:
    def __init__(self, context):
        self.images = []
        self.textures = []
        self.instances = []

        self.load_sprites(context)

    def load_sprites(self, context):
        root = ROOT_DIR
        directory = root / "assets/sprites/effects/blood"

        for path in sorted(directory.glob("splatter_*.png")):
            image = pygame.image.load(str(path))

            texture = create_blood_texture(context, image)

            self.images.append(image)
            self.textures.append(texture)

    def reset(self):
        self.instances.clear()

    def spawn(self, position, direction):
        if not self.textures:
            return

        instance = {
            "position": pygame.Vector3(position),
            "velocity": pygame.Vector3(direction) * 0.35,
            "texture": random.choice(self.textures),
            "size": random.uniform(*BloodSettings.SPLATTER_SIZE),
            "rotation": random.uniform(-math.pi, math.pi),
            "elapsed": 0.0,
        }

        self.instances.append(instance)

    def update(self, dt):
        duration = BloodSettings.SPLATTER_DURATION

        for instance in self.instances:
            instance["elapsed"] += dt
            instance["position"] += instance["velocity"] * dt

        self.instances = [
            instance for instance in self.instances if instance["elapsed"] < duration
        ]

    def get_render_data(self):
        duration = BloodSettings.SPLATTER_DURATION
        start_scale = BloodSettings.SPLATTER_START_SCALE

        for instance in self.instances:
            progress = instance["elapsed"] / duration

            expansion = 1.0 - (1.0 - progress) ** 3

            scale = start_scale + (1.0 - start_scale) * expansion

            size = instance["size"] * scale
            opacity = 1.0 - progress**2

            yield (
                instance["position"],
                instance["texture"],
                size,
                instance["rotation"],
                opacity,
            )

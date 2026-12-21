import math
import random

import moderngl
import pygame

from settings import BloodSettings, PhysicsSettings

from .blood_splatter import create_blood_texture


class BloodParticles:
    def __init__(self, context, images):
        self.textures = []

        self.texture_array = None
        self.texture_layers = {}

        self.particles = []

        self.create_textures(context, images)

    def create_textures(self, context, images):
        if not images:
            return

        count = BloodSettings.PARTICLE_VARIATIONS
        layers = []

        for index in range(count):
            source = random.choice(images)
            image = self.create_particle_image(source)

            texture = create_blood_texture(context, image)

            self.textures.append(texture)
            self.texture_layers[id(texture)] = index

            layers.append(pygame.image.tobytes(image, "RGBA", True))

        self.texture_array = context.texture_array(
            (16, 16, count),
            4,
            b"".join(layers),
        )

        self.texture_array.filter = (
            moderngl.NEAREST,
            moderngl.NEAREST,
        )

        self.texture_array.repeat_x = False
        self.texture_array.repeat_y = False

    def create_particle_image(self, source):
        size = 16

        image = pygame.Surface(
            (size, size),
            pygame.SRCALPHA,
        )

        mask = pygame.Surface(
            (size, size),
            pygame.SRCALPHA,
        )

        width, height = source.get_size()

        # Select a textured region of the original blood sprite.
        source_x = width // 2
        source_y = height // 2

        for _ in range(100):
            x = random.randrange(width)
            y = random.randrange(height)

            color = source.get_at((x, y))

            if color.a > 220 and color.r > color.g * 1.5:
                source_x = x
                source_y = y
                break

        # Irregular droplet shape.
        points = []

        stretch = random.uniform(0.7, 1.0)

        for index in range(10):
            angle = math.tau * index / 10

            radius = random.uniform(4.0, 6.5)

            x = 8 + math.cos(angle) * radius * stretch
            y = 8 + math.sin(angle) * radius

            points.append((round(x), round(y)))

        pygame.draw.polygon(
            mask,
            (255, 255, 255, 255),
            points,
        )

        # Preserve color variations from the original texture.
        base_color = source.get_at((source_x, source_y))

        for y in range(size):
            for x in range(size):
                if mask.get_at((x, y)).a == 0:
                    continue

                sample_x = source_x + (x - 8) * 2
                sample_y = source_y + (y - 8) * 2

                sample_x = max(0, min(width - 1, sample_x))
                sample_y = max(0, min(height - 1, sample_y))

                color = source.get_at((sample_x, sample_y))

                if color.a < 180 or color.r <= color.g * 1.5:
                    color = base_color

                brightness = random.uniform(0.8, 1.15)

                red = min(255, int(color.r * brightness))
                green = min(255, int(color.g * brightness))
                blue = min(255, int(color.b * brightness))

                image.set_at(
                    (x, y),
                    (red, green, blue, 255),
                )

        return image

    def reset(self):
        self.particles.clear()

    def spawn(self, position, direction):
        if not self.textures:
            return

        count = random.randint(*BloodSettings.PARTICLE_COUNT)

        direction = pygame.Vector3(direction)

        for _ in range(count):
            spread = pygame.Vector3(
                random.uniform(-0.8, 0.8),
                random.uniform(0.1, 0.9),
                random.uniform(-0.8, 0.8),
            )

            velocity = direction + spread

            if velocity.length_squared() > 0:
                velocity = velocity.normalize()

            speed = random.uniform(*BloodSettings.PARTICLE_SPEED)

            particle = {
                "position": pygame.Vector3(position),
                "velocity": velocity * speed,
                "texture": random.choice(self.textures),
                "size": random.uniform(*BloodSettings.PARTICLE_SIZE),
                "rotation": random.uniform(0.0, math.tau),
                "rotation_speed": random.uniform(-8.0, 8.0),
                "grounded": False,
                "elapsed": 0.0,
            }

            self.particles.append(particle)

        limit = BloodSettings.PARTICLE_LIMIT

        if len(self.particles) > limit:
            self.particles = self.particles[-limit:]

    def update(self, dt, get_surface_hit):
        active = []

        for particle in self.particles:
            particle["elapsed"] += dt

            if particle["grounded"]:
                lifetime = BloodSettings.PARTICLE_LIFETIME

                if particle["elapsed"] < lifetime:
                    active.append(particle)

                continue

            self.update_movement(
                particle,
                dt,
                get_surface_hit,
            )

            if particle["grounded"]:
                active.append(particle)

            elif particle["elapsed"] < BloodSettings.PARTICLE_MAX_AIR_TIME:
                active.append(particle)

        self.particles = active

    def update_movement(self, particle, dt, get_surface_hit):
        previous = particle["position"].copy()

        velocity = particle["velocity"]

        velocity.y -= PhysicsSettings.GRAVITY * dt

        position = previous + velocity * dt

        particle["rotation"] += particle["rotation_speed"] * dt

        hit = get_surface_hit(previous, position)

        if hit is None:
            particle["position"] = position
            return

        impact_position, normal = hit

        if normal[1] > 0.7 and velocity.y < 0:
            particle["position"] = pygame.Vector3(impact_position)
            particle["velocity"] = pygame.Vector3()
            particle["grounded"] = True
            particle["elapsed"] = 0.0
            return

        # Stop movement through walls.
        normal = pygame.Vector3(normal)

        if velocity.dot(normal) > 0:
            normal = -normal

        particle["position"] = pygame.Vector3(impact_position) + normal * 0.002

        particle["velocity"] = velocity.reflect(normal) * 0.25

    def get_airborne(self):
        for particle in self.particles:
            if not particle["grounded"]:
                yield (
                    particle["position"],
                    particle["texture"],
                    particle["size"],
                    particle["rotation"],
                    1.0,
                )

    def get_grounded(self):
        lifetime = BloodSettings.PARTICLE_LIFETIME
        fade_duration = BloodSettings.PARTICLE_FADE_DURATION

        for particle in self.particles:
            if not particle["grounded"]:
                continue

            remaining = lifetime - particle["elapsed"]

            opacity = min(1.0, remaining / fade_duration)
            opacity = max(0.0, opacity)

            yield (
                particle["position"],
                particle["texture"],
                particle["size"],
                opacity,
            )

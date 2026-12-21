import moderngl
import pygame

from settings import ROOT_DIR, BloodSettings

from rendering import sprites
from rendering.decals import Decal
from spatial import apply_pivot_displacement

from .blood_particles import BloodParticles
from .blood_splatter import BloodSplatter


class BloodPool:
    def __init__(self):
        self.reset()

    def reset(self):
        self.elapsed_time = 0.0
        self.radius = 0.0

        self.position = None

        self.settings = {}

    def configure(self, settings):
        self.reset()

        self.settings = settings

    def update(self, dt, position, angle, finished, grounded):
        if not finished or not grounded:
            return

        self.elapsed_time += dt

        self.update_radius()
        self.update_position(position, angle)

    def update_radius(self):
        growth_time = BloodSettings.POOL_GROWTH_TIME

        progress = min(self.elapsed_time / growth_time, 1.0)

        base_radius = self.settings.get(
            "blood_pool_radius",
            BloodSettings.POOL_RADIUS,
        )

        self.radius = base_radius * progress

    def update_position(self, position, angle):
        offset_x = self.settings.get("blood_pool_offset_x", 0.0)
        offset_y = self.settings.get("blood_pool_offset_y", 0.0)

        displacement = (offset_x, offset_y)

        self.position = apply_pivot_displacement(
            position,
            angle,
            displacement,
        )


class BloodOverlay:
    def __init__(self):
        self.image = self.load_image()
        self.reset()

    def load_image(self):
        root = ROOT_DIR
        path = root / BloodSettings.OVERLAY_PATH

        if not path.is_file():
            return None

        return pygame.image.load(str(path))

    def reset(self):
        self.opacity = 0.0

    def update(self, dt, health):
        settings = BloodSettings
        threshold = settings.OVERLAY_THRESHOLD

        if health <= threshold:
            duration = settings.OVERLAY_FADE_IN_DURATION

            self.opacity = min(1.0, self.opacity + dt / duration)

        elif health > threshold:
            duration = settings.OVERLAY_FADE_OUT_DURATION

            self.opacity = max(0.0, self.opacity - dt / duration)

    def render(self, canvas):
        if self.image is None or self.opacity <= 0:
            return

        opacity = int(BloodSettings.OVERLAY_OPACITY * self.opacity)

        self.image.set_alpha(opacity)
        canvas.blit(self.image, (0, 0))


class Blood:
    def __init__(self, context, load_shaders):
        self.enabled = BloodSettings.ENABLED

        self.context = context
        self.pools = {}

        self.decal = None
        self.overlay = None

        program = load_shaders("decal")

        root = ROOT_DIR
        path = root / "assets/sprites/effects/blood/pool.png"

        texture = sprites.load_sprite_texture(context, path)

        self.decal = Decal(context, program, texture)
        self.overlay = BloodOverlay()
        self.splatter = BloodSplatter(context)

        self.particles = BloodParticles(
            context,
            self.splatter.images,
        )

    def reset(self):
        self.pools.clear()
        self.overlay.reset()
        self.splatter.reset()
        self.particles.reset()

    def load_geometry(self, objects, lighting):
        self.reset()

        self.decal.load_geometry(objects, lighting)

    def get_programs(self):
        return (self.decal.program,)

    def set_enabled(self, enabled):
        self.enabled = enabled

        self.reset()

    def spawn_hit(self, position, direction):
        if not self.enabled:
            return

        self.splatter.spawn(position, direction)
        self.particles.spawn(position, direction)

    def update(
        self,
        dt,
        entities,
        player_health,
        get_surface_hit,
    ):
        if not self.enabled:
            return

        self.overlay.update(dt, player_health)

        self.splatter.update(dt)

        self.particles.update(
            dt,
            get_surface_hit,
        )

        for entity in entities:
            if not entity.dead:
                continue

            if not entity.animation.finished:
                continue

            if not entity.grounded:
                continue

            if entity.support_height is None:
                continue

            resource = entity.resources["animations"][entity.animation_name]
            settings = resource["settings"]

            x, z = entity.position
            position = (x, entity.support_height, z)

            displacement = entity.animation.pivot_displacement

            if "default" in entity.animation.directions:
                displacement = (0.0, 0.0)

            if displacement is None:
                continue

            pivot_angle = entity.angle

            position = apply_pivot_displacement(
                position,
                pivot_angle,
                displacement,
            )

            if entity not in self.pools:
                pool = BloodPool()
                pool.configure(settings)

                self.pools[entity] = pool

            pool = self.pools[entity]

            pool.update(
                dt,
                position,
                entity.angle,
                entity.animation.finished,
                entity.grounded,
            )

    def render(self, framebuffer, projection, view, camera_position, frustum):
        if not self.enabled:
            return

        self.decal.configure_camera(
            projection,
            view,
            camera_position,
            frustum,
        )

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        framebuffer.depth_mask = False
        self.context.depth_func = "<="

        decals = []

        # Blood pools
        for pool in self.pools.values():
            if pool.radius > 0:
                decals.append(
                    (
                        pool.position,
                        pool.radius,
                        1.0,
                        0.0001,
                        -1,
                    )
                )

        # Grounded blood particles
        for position, texture, size, opacity in self.particles.get_grounded():
            layer = self.particles.texture_layers[id(texture)]

            decals.append(
                (
                    tuple(position),
                    size * 0.6,
                    opacity,
                    size,
                    layer,
                )
            )

        if decals:
            self.decal.render(
                decals,
                self.particles.texture_array,
            )

        self.context.depth_func = "<"
        framebuffer.depth_mask = True

        self.context.disable(moderngl.BLEND)

    def render_airborne(
        self,
        framebuffer,
        view,
        camera_position,
        render_sprite_instances,
        frustum,
    ):
        if not self.enabled:
            return

        effects = [
            *self.splatter.get_render_data(),
            *self.particles.get_airborne(),
        ]

        effects = [
            effect
            for effect in effects
            if frustum.intersects_sphere(
                tuple(effect[0]),
                effect[2] * 0.707107 + 0.0001,
            )
        ]

        if not effects:
            return

        camera = pygame.Vector3(camera_position)

        effects.sort(
            key=lambda effect: camera.distance_squared_to(effect[0]),
            reverse=True,
        )

        self.context.enable(moderngl.BLEND)

        self.context.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
            moderngl.ONE,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )

        framebuffer.depth_mask = False

        render_sprite_instances(effects, view)

        framebuffer.depth_mask = True

        self.context.disable(moderngl.BLEND)

    def render_overlay(self, canvas):
        if not self.enabled:
            return

        self.overlay.render(canvas)

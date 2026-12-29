from settings import VolumetricSettings
from settings import PhysicsSettings
from spatial_grid import SpatialGrid

import geometry as collision


class World:
    def __init__(self, map_data):
        self.id = map_data["id"]
        self.objects = map_data["objects"]

        self.collision_meshes = collision.prepare_collision_geometry(self.objects)

        self.collision_grid = SpatialGrid(
            self.collision_meshes,
            PhysicsSettings.GRID_CELL_SIZE,
        )

        self.entities = []
        self.entity_grid = None
        self.entity_indices = {}

        self.items = []

        self.directory = map_data["directory"]

        environment = map_data["environment"]

        self.sky = None
        sky_filename = environment.get("sky")

        if sky_filename is not None:
            sky_path = self.directory / sky_filename

            if sky_path.is_file():
                self.sky = sky_path

        self.ambient = environment.get("ambient", {})

        self.lights = [
            obj
            for obj in self.objects
            if obj["type"] == "light" and obj.get("enabled", True)
        ]

        self.lighting = {
            "luminosity": self.ambient.get("energy", 0.4),
            "light_color": tuple(self.ambient.get("color", (255, 255, 255))),
        }

        settings = map_data["settings"]

        self.sky_energy = environment.get("sky_energy", 1.0)

        light_beams = settings.get("light_beams", {})

        self.light_beams = {
            "enabled": light_beams.get("enabled", VolumetricSettings.ENABLED),
            "opacity": light_beams.get("opacity", VolumetricSettings.OPACITY),
        }

        legacy_fog = settings.get("fog", {})
        exported_fog = environment.get("fog", {})
        fog = exported_fog if "depth_begin" in exported_fog else legacy_fog
        fog_color = fog.get("color", [0, 0, 0])

        if fog_color == "ambient":
            luminosity = self.lighting["luminosity"]
            light_color = self.lighting["light_color"]
            fog_color = tuple(
                max(0, min(255, round(channel * luminosity))) for channel in light_color
            )

        self.fog = {
            "enabled": fog.get("enabled", False),
            "color": tuple(fog_color),
            "start": fog.get("depth_begin", fog.get("start", 1.0)),
            "end": fog.get("depth_end", fog.get("end", 16.0)),
            "intensity": fog.get("density", fog.get("intensity", 0.8)),
            "curve": fog.get("depth_curve", 1.0),
            "mode": fog.get("mode", 1),
            "sky_affect": fog.get("sky_affect", 0.0),
            "light_energy": fog.get("light_energy", 1.0),
        }

    def get_entity_bounds(self, entity):
        x, z = entity.position
        radius = entity.radius

        return (
            (x - radius, 0, z - radius),
            (x + radius, 0, z + radius),
        )

    def set_entities(self, entities):
        self.entities = entities

        entries = []
        
        self.entity_indices.clear()

        for index, entity in enumerate(entities):
            self.entity_indices[id(entity)] = index

            entries.append(
                {
                    "entity": entity,
                    "bounds": self.get_entity_bounds(entity),
                }
            )

        self.entity_grid = SpatialGrid(
            entries,
            PhysicsSettings.ENTITY_GRID_CELL_SIZE,
        )

    def update_entity(self, entity):
        index = self.entity_indices[id(entity)]
        bounds = self.get_entity_bounds(entity)

        self.entity_grid.update_bounds(index, bounds)

    def check_collision(self, entity, position, radius, y):
        meshes = self.collision_grid.query_circle(position, radius)

        correction = collision.get_geometry_collision(
            position,
            radius,
            y,
            entity.height,
            meshes,
        )

        if correction is not None:
            return correction

        if not entity.solid:
            return None

        return self.check_entity_collision(entity, position, radius, y)

    def check_entity_collision(self, entity, position, radius, y):
        candidates = self.entity_grid.query_circle(position, radius)

        for entry in candidates:
            other = entry["entity"]

            if other is entity or not other.solid:
                continue

            correction = collision.get_cylinder_collision_correction(
                position,
                radius,
                y,
                entity.height,
                other.position,
                other.radius,
                other.y,
                other.height,
            )

            if correction is not None:
                return correction

        return None

    def get_support_height(self, position, radius, y, include_steep=False):
        meshes = self.collision_grid.query_circle(position, radius)

        return collision.get_geometry_support_height(
            position,
            radius,
            y,
            meshes,
            include_steep=include_steep,
        )

    def get_ceiling_height(self, position, radius, minimum_height, maximum_height):
        meshes = self.collision_grid.query_circle(position, radius)

        return collision.get_geometry_ceiling_height(
            position,
            radius,
            minimum_height,
            maximum_height,
            meshes,
        )

    def has_vertical_clearance(
        self, position, radius, bottom, current_height, target_height
    ):
        meshes = self.collision_grid.query_circle(position, radius)

        return collision.has_vertical_clearance(
            position,
            radius,
            bottom,
            current_height,
            target_height,
            meshes,
        )

    def has_line_of_sight(self, start, end):
        meshes = self.collision_grid.query_segment(start, end)

        return not collision.intersects_geometry(start, end, meshes)

    def get_surface_hit(self, start, end):
        meshes = self.collision_grid.query_segment(start, end)

        return collision.get_geometry_intersection(start, end, meshes)

import math


class SpatialGrid:
    def __init__(self, meshes, cell_size):
        self.meshes = meshes
        self.cell_size = cell_size
        self.cells = {}

        self.build()

    def get_cells(self, min_x, min_z, max_x, max_z):
        start_x = math.floor(min_x / self.cell_size)
        start_z = math.floor(min_z / self.cell_size)

        end_x = math.floor(max_x / self.cell_size)
        end_z = math.floor(max_z / self.cell_size)

        for x in range(start_x, end_x + 1):
            for z in range(start_z, end_z + 1):
                yield x, z

    def build(self):
        self.cells.clear()

        for index, mesh in enumerate(self.meshes):
            minimum, maximum = mesh["bounds"]

            min_x, _, min_z = minimum
            max_x, _, max_z = maximum

            for cell in self.get_cells(min_x, min_z, max_x, max_z):
                self.cells.setdefault(cell, []).append(index)

    def query(self, min_x, min_z, max_x, max_z):
        indices = set()

        for cell in self.get_cells(min_x, min_z, max_x, max_z):
            indices.update(self.cells.get(cell, ()))

        return [self.meshes[index] for index in sorted(indices)]

    def query_circle(self, position, radius):
        min_x = position.x - radius
        min_z = position.y - radius

        max_x = position.x + radius
        max_z = position.y + radius

        return self.query(min_x, min_z, max_x, max_z)

    def query_segment(self, start, end):
        start_x, _, start_z = start
        end_x, _, end_z = end

        min_x = min(start_x, end_x)
        min_z = min(start_z, end_z)

        max_x = max(start_x, end_x)
        max_z = max(start_z, end_z)

        return self.query(min_x, min_z, max_x, max_z)

    def update_bounds(self, index, bounds):
        mesh = self.meshes[index]

        minimum, maximum = mesh["bounds"]

        previous_cells = set(
            self.get_cells(
                minimum[0],
                minimum[2],
                maximum[0],
                maximum[2],
            )
        )

        minimum, maximum = bounds

        current_cells = set(
            self.get_cells(
                minimum[0],
                minimum[2],
                maximum[0],
                maximum[2],
            )
        )

        mesh["bounds"] = bounds

        for cell in previous_cells - current_cells:
            indices = self.cells[cell]
            indices.remove(index)

            if not indices:
                del self.cells[cell]

        for cell in current_cells - previous_cells:
            self.cells.setdefault(cell, []).append(index)

import numpy as np


class Frustum:
    def __init__(self):
        self.planes = None

    def update(self, projection, view):
        matrix = projection @ view

        planes = np.array(
            [
                matrix[3] + matrix[0],
                matrix[3] - matrix[0],
                matrix[3] + matrix[1],
                matrix[3] - matrix[1],
                matrix[3] + matrix[2],
                matrix[3] - matrix[2],
            ]
        )

        lengths = np.linalg.norm(planes[:, :3], axis=1)

        self.planes = planes / lengths[:, None]

    def intersects_bounds(self, minimum, maximum):
        normals = self.planes[:, :3]

        vertices = np.where(
            normals >= 0,
            maximum,
            minimum,
        )

        distances = np.sum(normals * vertices, axis=1)
        distances += self.planes[:, 3]

        return bool(np.all(distances >= -0.0001))

    def intersects_sphere(self, position, radius):
        distances = self.planes[:, :3] @ position
        distances += self.planes[:, 3]

        return bool(np.all(distances >= -radius))


class World:
    def __init__(self):
        self.grid = [
            [3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 0, 0, 4, 4, 0, 0, 0, 0, 3],
            [3, 0, 0, 4, 4, 0, 0, 0, 0, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 0, 0, 0, 0, 0, 2, 2, 0, 3],
            [3, 0, 0.2, 0.4, 0, 0, 2, 2, 0, 3],
            [3, 0, 0, 0, 0, 0, 0, 0, 0, 3],
            [3, 3, 3, 3, 3, 3, 3, 3, 3, 3],
        ]

        self.width = len(self.grid[0])
        self.height = len(self.grid)

    def contains(self, x, y):
        return (
            0 <= x < self.width
            and 0 <= y < self.height
        )

    def get_height(self, x, y):
        if not self.contains(x, y):
            return 0

        column = int(x)
        row = int(y)

        return self.grid[row][column]

    def is_solid(self, x, y):
        if not self.contains(x, y):
            return True

        return self.get_height(x, y) > 0
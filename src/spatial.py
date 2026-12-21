import math


def apply_pivot_displacement(position, angle, displacement):
    x, y, z = position
    lateral, longitudinal = displacement

    offset_x = lateral * math.cos(angle)
    offset_x -= longitudinal * math.sin(angle)

    offset_z = -lateral * math.sin(angle)
    offset_z -= longitudinal * math.cos(angle)

    return x + offset_x, y, z + offset_z

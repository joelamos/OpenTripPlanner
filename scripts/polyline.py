"""Decode the encoded polylines of the OpenTripPlanner API into (lon, lat) pairs."""


def decode(text):
    points, i, position = [], 0, [0, 0]
    while i < len(text):
        for axis in (0, 1):
            shift = value = 0
            while True:
                b = ord(text[i]) - 63
                i += 1
                value |= (b & 31) << shift
                shift += 5
                if b < 32:
                    break
            position[axis] += ~(value >> 1) if value & 1 else value >> 1
        points.append((position[1] / 1e5, position[0] / 1e5))
    return points

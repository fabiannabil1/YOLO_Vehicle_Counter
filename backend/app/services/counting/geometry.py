from __future__ import annotations

from typing import Iterable, Tuple


def point_in_polygon(point: Tuple[float, float], polygon: Iterable[Tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    points = list(polygon)
    if len(points) < 3:
        return False
    j = len(points) - 1
    for i in range(len(points)):
        xi, yi = points[i]
        xj, yj = points[j]
        intersect = ((yi > y) != (yj > y)) and (
            x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi
        )
        if intersect:
            inside = not inside
        j = i
    return inside


def line_side(p1: Tuple[float, float], p2: Tuple[float, float], p: Tuple[float, float]) -> float:
    return (p2[0] - p1[0]) * (p[1] - p1[1]) - (p2[1] - p1[1]) * (p[0] - p1[0])


def crossing_direction(prev_side: float, curr_side: float) -> str | None:
    if prev_side == 0 or curr_side == 0:
        return None
    if prev_side < 0 < curr_side:
        return "neg_to_pos"
    if prev_side > 0 > curr_side:
        return "pos_to_neg"
    return None

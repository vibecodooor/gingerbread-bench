"""Area-matched transfer instances in centimetres. The Classic registry stays independent."""

import math
from dataclasses import dataclass

import numpy as np

from .dough import DoughProfile, ORGANIC_DOUGH
from .optimizer import SHEET_AREA_CM2, SHEET_R_ORGANIC
from .shapes import polygon_area_and_centroid, seg_seg_min_dist_sq


@dataclass(frozen=True)
class Sheet:
    profile: DoughProfile
    a: float
    b: float


def sheets() -> dict[str, Sheet]:
    result = {"classic_organic": Sheet(ORGANIC_DOUGH, SHEET_R_ORGANIC, SHEET_R_ORGANIC)}
    profiles = [
        (DoughProfile("elongated_ribbon", "Elongated ribbon", 3.4), 3.5),
        (DoughProfile("indented_kidney", "Indented kidney", 2, ((1, -.36, 0), (2, -.25, 0))), 1.15),
        (DoughProfile("twin_lobe", "Twin lobe", 2, ((2, .42, 0),)), 1.1),
    ]
    for profile, aspect in profiles:
        b = math.sqrt(SHEET_AREA_CM2 / profile.exact_area(aspect, 1))
        result[profile.key] = Sheet(profile, aspect * b, b)
    return result


# Integer outlines in cm. The notch in the fork and the U are open to the exterior.
OUTLINES = {
    "tile": [(0, 0), (4, 0), (4, 3), (0, 3)],
    "diamond": [(0, 1), (3, 0), (6, 1), (3, 3)],
    "house": [(0, 0), (5, 0), (5, 2), (2, 5), (0, 2)],
    "elbow": [(0, 0), (5, 0), (5, 1), (2, 1), (2, 4), (0, 4)],
    "horseshoe": [(0, 0), (5, 0), (5, 4), (4, 4), (4, 1), (1, 1), (1, 4), (0, 4)],
    "fork": [(0, 0), (5, 0), (5, 4), (4, 4), (4, 1), (3, 1), (3, 4), (2, 4),
             (2, 1), (1, 1), (1, 4), (0, 4)],
}


def cutters() -> dict[str, np.ndarray]:
    result = {}
    for name, outline in OUTLINES.items():
        vertices = np.asarray(outline, dtype=float)
        ends = np.roll(vertices, -1, axis=0)
        for i in range(len(vertices)):
            for j in range(i + 2, len(vertices)):
                if i == 0 and j == len(vertices) - 1:
                    continue
                if seg_seg_min_dist_sq(vertices[i:i+1], ends[i:i+1], vertices[j:j+1], ends[j:j+1]) == 0:
                    raise ValueError(f"{name} has intersecting non-adjacent edges")
        area, center = polygon_area_and_centroid(vertices)
        if not area > 0:
            raise ValueError(f"{name} has no area")
        result[name] = vertices - center
    return result

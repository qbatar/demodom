"""Coordinates and dimensional rules for the Carino pilot. No Blender dependencies."""
import math
from itertools import combinations


def walls(model, dimensions):
    if model["modelId"] == "newhouse":
        from .newhouse import walls as plan
        return plan(model, dimensions)
    w, d = dimensions["width"], dimensions["depth"]
    g = model["geometry"]
    if g["rule"] != "carino-gable-v1":
        raise ValueError("Nieznana reguła geometrii")
    x, y = w - g["porchWidth"], g["porchDepth"]
    corners = {
        "front-left": (0, 0), "front-right": (w, 0),
        "porch-outer": (x, 0), "porch-inner": (x, y), "right-start": (w, y),
        "rear-right": (w, d), "rear-left": (0, d),
    }
    return {name: (corners[a], corners[b]) for name, (a, b) in model["walls"].items()}


def floor_z(model, wall):
    return model["geometry"]["atticFloorZ"] if wall.endswith("-gable") else 0


def opening_center(model, dimensions, opening):
    wall = opening["wall"]
    a, b = walls(model, dimensions)[wall]
    fraction = opening["offset"] / math.dist(a, b)
    x, y = (start + (end - start) * fraction for start, end in zip(a, b))
    return x, y, floor_z(model, wall) + opening["sill"] + opening["height"] / 2


def to_web(point):
    x, y, z = point
    return x, z, -y


def from_web(point):
    x, y, z = point
    return x, -z, y


def ridge_z(model, dimensions):
    slope = math.tan(math.radians(model["geometry"]["pitchDegrees"]))
    shape=model['geometry'].get('shape')
    base=dimensions['wallHeight']
    if shape and shape!='Dwuspadowy' and model['modelId']=='carino':base+=1.65
    if shape=='Płaski':return base+model['geometry']['parapet']
    return base+dimensions['width']*(1 if shape=='Jednospadowy' else .5)*slope


def check_geometry(model, config):
    if model["modelId"] == "newhouse":
        from .newhouse import check
        return check(model, config)
    g = model["geometry"]
    dimensions = config["dimensions"]
    segments = walls(model, dimensions)
    intervals = {}
    eps = 1e-9
    for name, opening in config["openings"].items():
        wall = opening["wall"]
        length = math.dist(*segments[wall])
        if opening["offset"] > length:
            raise ValueError(f"{name}: środek poza ścianą {wall}")
        half = opening["width"] / 2
        left, right = opening["offset"] - half, opening["offset"] + half
        edge = min(left, length - right)
        if edge < g["cornerClearance"] - eps:
            raise ValueError(f"{name}: za blisko narożnika ściany {wall}")
        if wall == "front" and edge < g["frontRevealClearance"] - eps:
            raise ValueError(f"{name}: za blisko przylegającej ściany wnęki lub boku domu")
        if wall == 'left' and (left<.37 or length-right<.46):
            raise ValueError(f'{name}: kolizja z rurą spustową')
        if wall == "entry" and left < g["frontRevealClearance"] - eps:
            raise ValueError(f"{name}: za blisko przylegającej ściany frontowej")
        if wall == "right":
            start, end = g["rightPipeClearance"]
            if left < start - eps or length - right < end - eps:
                raise ValueError(f"{name}: kolizja parapetu z rurą spustową na ścianie {wall}")
        if wall == "rear" and left < g["frontRevealClearance"] - eps:
            raise ValueError(f"{name}: za blisko przylegającej ściany bocznej")
        # Sill overhang on the ground floor, timber casing against the 30 mm recessed stack above.
        if wall in ("rear", "rear-gable") and right > g["rearChimneyStart"] - .04 + eps:
            raise ValueError(f"{name}: strefa komina na ścianie {wall}")
        top = floor_z(model, wall) + opening["sill"] + opening["height"]
        if wall.endswith("-gable") and g.get('shape','Dwuspadowy')!='Dwuspadowy':
            if top>dimensions['wallHeight']+1.50:
                raise ValueError('Za mało miejsca pod nowym dachem')
        elif wall.endswith("-gable"):
            roof = dimensions["wallHeight"] + edge * math.tan(math.radians(g["pitchDegrees"]))
            if top > roof - g["roofClearance"] + eps:
                raise ValueError(f"{name}: zbyt blisko połaci dachu")
        elif top > g["groundCeilingZ"] + eps:
            raise ValueError(f"{name}: przekroczona wysokość parteru")
        intervals.setdefault(wall, []).append((name, left, right))
    for wall, spans in intervals.items():
        for (a, _, end), (b, start, _) in combinations(sorted(spans, key=lambda span: span[1]), 2):
            if start - end < g["openingGap"] - eps:
                raise ValueError(f"{a}, {b}: kolizja lub za mały odstęp na ścianie {wall}")

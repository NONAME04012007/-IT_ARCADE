"""Bug Hunter sectors built from primitives. Each level has its own look and layout."""
import math
import random

from ursina import Entity, Vec3

from core.fx import ball, box
from core.ui_manager import col

PALETTES = {
    1: dict(sky="#070b2e", floor="#0b1546", line="#22d3ee", accent="#a855f7", block="#14307a"),
    2: dict(sky="#061a1a", floor="#07302a", line="#fbbf24", accent="#22d3ee", block="#10201f"),
    3: dict(sky="#0a0a24", floor="#0e1230", line="#3b82f6", accent="#22d3ee", block="#141a40"),
    4: dict(sky="#150626", floor="#1c0b33", line="#ef4444", accent="#3b82f6", block="#2c1048"),
    5: dict(sky="#05030f", floor="#0b0a2a", line="#a855f7", accent="#22d3ee", block="#1a1550"),
}


class SectorInfo:
    """What the game needs to know about a built sector."""

    def __init__(self):
        self.obstacles = []      # (cx, cz, half_w, half_d)
        self.terminals = []      # [(x, z, entity_core)]
        self.reactor = None      # (x, z, radius)
        self.animated = []       # callables(t)


def build_sector(root, level, arena, n_obstacles, n_terminals, rng=None):
    rng = rng or random.Random(level * 101)
    pal = PALETTES[level]
    info = SectorInfo()
    a = arena
    box(root, (0, -0.3, 0), (a * 2 + 6, 0.6, a * 2 + 6), pal["floor"])
    for i in range(-int(a), int(a) + 1, 4):                     # circuit grid lines
        box(root, (i, 0.02, 0), (0.08, 0.04, a * 2), pal["line"], alpha=0.8)
        box(root, (0, 0.02, i), (a * 2, 0.04, 0.08), pal["line"], alpha=0.8)
    # sector boundary wall markers (escape line)
    for s in (-1, 1):
        box(root, (s * a, 0.4, 0), (0.25, 0.8, a * 2), "#ef4444", alpha=0.55)
        box(root, (0, 0.4, s * a), (a * 2, 0.8, 0.25), "#ef4444", alpha=0.55)
    _decor[level](root, a, pal, rng, info)
    _scatter_obstacles(root, level, a, n_obstacles, pal, rng, info)
    _terminals(root, a, n_terminals, pal, rng, info)
    # floating bits
    for i in range(24):
        b = box(root, (rng.uniform(-a, a) * 1.2, rng.uniform(3, 9), rng.uniform(-a, a) * 1.2), 0.18,
                rng.choice([pal["line"], pal["accent"]]), alpha=0.8)
        info.animated.append(_bob(b, rng.uniform(0, 6)))
    return info


def _bob(entity, phase):
    base = entity.y

    def f(t):
        entity.y = base + math.sin(t * 1.2 + phase) * 0.4
        entity.rotation_y = t * 40
    return f


def _clear_of_center(x, z, r=5.0):
    return math.hypot(x, z) > r


def _scatter_obstacles(root, level, a, n, pal, rng, info):
    tries = 0
    while len(info.obstacles) < n and tries < 200:
        tries += 1
        x, z = rng.uniform(-a * 0.8, a * 0.8), rng.uniform(-a * 0.8, a * 0.8)
        hw, hd = rng.uniform(0.9, 1.8), rng.uniform(0.9, 1.8)
        if not _clear_of_center(x, z, 6.0) or any(math.hypot(x - o[0], z - o[1]) < 5 for o in info.obstacles):
            continue
        if any(math.hypot(x - t[0], z - t[1]) < 5 for t in info.terminals):
            continue
        info.obstacles.append((x, z, hw, hd))
        h = {1: 2.5, 2: 1.6, 3: 3.5, 4: 2.8, 5: 2.2}[level]
        box(root, (x, h / 2, z), (hw * 2, h, hd * 2), pal["block"])
        box(root, (x, h + 0.05, z), (hw * 2 + 0.1, 0.1, hd * 2 + 0.1), pal["accent"])
        if level == 2:     # chip pins
            for k in range(-2, 3):
                box(root, (x + k * 0.4, 0.15, z + hd + 0.12), (0.12, 0.3, 0.25), "#fbbf24")
        if level == 4:     # shards
            box(root, (x + 0.3, h + 0.6, z), (0.3, 1.2, 0.3), "#ef4444", rotation=Vec3(15, 20, 25))


def _terminals(root, a, count, pal, rng, info):
    for i in range(count):
        ang = i / max(1, count) * math.tau + 0.5
        x, z = math.cos(ang) * a * 0.5, math.sin(ang) * a * 0.5
        box(root, (x, 0.3, z), (1.6, 0.6, 1.6), "#1e293b")
        core = box(root, (x, 1.2, z), (0.6, 1.2, 0.6), "#7f1d1d")       # dark until restored
        ring = box(root, (x, 0.07, z), (4.0, 0.06, 4.0), "#ef4444", alpha=0.35)
        info.terminals.append((x, z, core, ring))


def restore_terminal(term):
    from core.ui_manager import col as c
    term[2].color = c("#22d3ee")
    term[3].color = c("#22d3ee", 0.45)


# ---- per-level decoration --------------------------------------------------------

def _city(root, a, pal, rng, info):
    for i in range(18):
        ang = i / 18 * math.tau
        r = a + 5 + rng.uniform(0, 3)
        h = rng.uniform(8, 20)
        x, z = math.cos(ang) * r, math.sin(ang) * r
        box(root, (x, h / 2, z), (3.0, h, 3.0), pal["block"])
        for k in range(int(h // 3)):
            box(root, (x * 0.985, 2 + k * 3, z * 0.985), (3.1, 0.15, 3.1), rng.choice([pal["line"], pal["accent"]]))
    for i in range(5):     # glowing platforms
        ang = i / 5 * math.tau
        box(root, (math.cos(ang) * 9, 0.15, math.sin(ang) * 9), (3, 0.3, 3), pal["accent"], alpha=0.6)


def _motherboard(root, a, pal, rng, info):
    for i in range(6):     # oversized capacitors
        ang = i / 6 * math.tau
        r = a + 4
        x, z = math.cos(ang) * r, math.sin(ang) * r
        box(root, (x, 4, z), (2.4, 8, 2.4), "#0f766e")
        box(root, (x, 8.1, z), (2.6, 0.3, 2.6), "#9fb3d9")
    box(root, (0, 0.05, 0), (a * 2, 0.04, 1.2), "#b45309", alpha=0.7)      # copper traces
    box(root, (0, 0.05, 0), (1.2, 0.04, a * 2), "#b45309", alpha=0.7)
    box(root, (0, 0.06, 0), (7, 0.12, 7), "#111827")                          # central processor
    box(root, (0, 0.15, 0), (4, 0.1, 4), "#22d3ee", alpha=0.7)


def _server(root, a, pal, rng, info):
    for side in (-1, 1):
        for k in range(-int(a // 3), int(a // 3) + 1):
            z = k * 3.2
            box(root, (side * (a + 3), 4, z), (2.2, 8, 2.8), "#0b1030")
            led = box(root, (side * (a + 1.8), rng.uniform(1, 7), z), (0.1, 0.2, 0.9),
                      rng.choice(["#34d399", "#3b82f6", "#22d3ee"]))
            info.animated.append(_bob(led, rng.uniform(0, 6)))
    for k in range(3):     # floating information panels
        p = box(root, (-8 + k * 8, 6 + k, -a * 0.9), (5, 3, 0.1), "#22d3ee", alpha=0.25)
        info.animated.append(_bob(p, k))
    for z in (-a * 0.4, a * 0.4):      # data tunnel arches
        box(root, (-4, 2.5, z), (0.4, 5, 0.4), "#3b82f6", alpha=0.6)
        box(root, (4, 2.5, z), (0.4, 5, 0.4), "#3b82f6", alpha=0.6)
        box(root, (0, 5, z), (8.4, 0.4, 0.4), "#3b82f6", alpha=0.6)


def _corrupted(root, a, pal, rng, info):
    for i in range(14):
        ang = i / 14 * math.tau
        r = a + rng.uniform(3, 7)
        box(root, (math.cos(ang) * r, rng.uniform(2, 6), math.sin(ang) * r),
            (rng.uniform(1, 3), rng.uniform(4, 12), rng.uniform(1, 3)), pal["block"],
            rotation=Vec3(rng.uniform(-20, 20), rng.uniform(0, 90), rng.uniform(-20, 20)))
    for i in range(30):
        b = box(root, (rng.uniform(-a, a), rng.uniform(2, 8), rng.uniform(-a, a)), 0.25,
                rng.choice(["#ef4444", "#3b82f6"]), alpha=0.85)
        info.animated.append(_bob(b, rng.uniform(0, 6)))


def _reactor(root, a, pal, rng, info):
    core = ball(root, (0, 5, 0), 3.2, "#22d3ee", alpha=0.85)
    ring1 = box(root, (0, 5, 0), (7, 0.2, 7), "#a855f7", alpha=0.6)
    ring2 = box(root, (0, 5, 0), (0.2, 7, 7), "#3b82f6", alpha=0.6)
    box(root, (0, 1.2, 0), (1.2, 2.4, 1.2), "#1a1550")
    pad = box(root, (0, 0.08, a * 0.55), (4.5, 0.16, 4.5), "#fbbf24", alpha=0.35)
    info.reactor = (0.0, a * 0.55, 2.4, pad)
    info.animated.append(lambda t: (setattr(core, "scale", 3.0 + math.sin(t * 2) * 0.35),
                                    setattr(ring1, "rotation_y", t * 50),
                                    setattr(ring2, "rotation_x", t * 35)))
    for i in range(8):
        ang = i / 8 * math.tau
        r = a + 4
        box(root, (math.cos(ang) * r, 6, math.sin(ang) * r), (1.6, 12, 1.6), pal["block"])


_decor = {1: _city, 2: _motherboard, 3: _server, 4: _corrupted, 5: _reactor}

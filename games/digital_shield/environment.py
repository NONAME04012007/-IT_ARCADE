"""3D defense arena: tiles, server nodes, spawn portals, tower and threat models."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from core.ui_manager import col
from games.digital_shield.defense_system import COLS, ROWS, TILE, TOWERS, path_tiles, tile_to_world


class Arena:
    def __init__(self, root, defense, on_tile_click):
        self.root = Entity(parent=root)
        r = self.root
        self.tiles = {}
        self.base_color = {}
        path_set = set()
        from games.digital_shield.defense_system import MAPS
        for pts in MAPS[defense.level]:
            path_set |= path_tiles(pts)
        for c in range(COLS):
            for rr in range(ROWS):
                x, z = tile_to_world(c, rr)
                if (c, rr) in path_set:
                    box(r, (x, -0.02, z), (TILE * 0.96, 0.08, TILE * 0.96), "#0e7490", 0.85)
                else:
                    t = Entity(parent=r, model="cube", position=Vec3(x, 0.0, z), scale=(TILE * 0.94, 0.14, TILE * 0.94),
                               color=col("#0b1a3a", 0.95), collider="box")
                    t.on_click = lambda tile=(c, rr): on_tile_click(tile)
                    self.tiles[(c, rr)] = t
                    self.base_color[(c, rr)] = "#0b1a3a"
        box(r, (0, -0.25, 0), (COLS * TILE + 3, 0.2, ROWS * TILE + 3), "#030a18")
        for i in range(-8, 9, 2):                      # holographic monitoring displays on the far edge
            box(r, (i * 1.0, 1.3, ROWS * TILE / 2 + 1.2), (1.4, 0.9, 0.05), "#22d3ee", 0.35)
        for i in range(0, 9):                          # digital barrier posts
            box(r, (-COLS * TILE / 2 - 0.6, 0.4, -ROWS * TILE / 2 + i * 1.3), (0.15, 0.8, 0.15), "#3b82f6", 0.8)
        self.portals = []
        for p in defense.paths:
            x, z = p.points[0]
            ring = Entity(parent=r, position=Vec3(x, 0.6, z))
            for k in range(8):
                a = k / 8 * math.tau
                box(ring, (math.cos(a) * 0.7, math.sin(a) * 0.7, 0), 0.14, "#ff4d5e")
            ring.rotation_y = 90
            self.portals.append(ring)
        self.nodes = []
        for n in defense.nodes:
            m = Entity(parent=r, position=Vec3(n.pos[0], 0.0, n.pos[1]))
            box(m, (0, 0.9, 0), (0.9, 1.8, 0.9), "#111c3a")
            for k in range(4):
                box(m, (0, 0.35 + k * 0.4, -0.46), (0.6, 0.1, 0.03), "#22d3ee")
            dome = ball(m, (0, 0.9, 0), 2.2, "#3b82f6", 0.0)
            self.nodes.append((m, dome))

    def highlight(self, tile, on, ok=True):
        t = self.tiles.get(tile)
        if t is not None:
            t.color = col(("#16a34a" if ok else "#b91c1c") if on else self.base_color[tile], 0.95)

    def update(self, dt, t, defense):
        for p in self.portals:
            p.rotation_z += 90 * dt
        for (m, dome), n in zip(self.nodes, defense.nodes):
            frac = n.shield / n.shield_max if n.shield_max else 0.0
            dome.color = col("#3b82f6", 0.38 * frac)


def tower_model(parent, kind, tile):
    x, z = tile_to_world(*tile)
    m = Entity(parent=parent, position=Vec3(x, 0.1, z))
    color = TOWERS[kind]["color"]
    box(m, (0, 0.15, 0), (1.0, 0.3, 1.0), "#1e293b")
    m.spin = None
    if kind == "firewall":
        box(m, (0, 0.7, 0), (0.9, 0.9, 0.3), color)
        for i in range(3):
            box(m, (-0.3 + i * 0.3, 1.3, 0), (0.18, 0.3, 0.18), "#fbbf24")
    elif kind == "filter":
        box(m, (0, 0.5, 0), (0.9, 0.25, 0.9), color, 0.9)
        box(m, (0, 0.8, 0), (0.6, 0.25, 0.6), color, 0.9)
        box(m, (0, 1.1, 0), (0.3, 0.3, 0.3), "#ffffff", 0.9)
    elif kind == "shield":
        ball(m, (0, 0.9, 0), 1.0, color, 0.65)
        ball(m, (0, 0.9, 0), 0.4, "#ffffff", 0.9)
    elif kind == "monitor":
        box(m, (0, 0.9, 0), (0.15, 1.2, 0.15), "#94a3b8")
        dish = ball(m, (0, 1.6, 0), (0.9, 0.18, 0.9), color)
        dish.rotation_x = -25
        m.spin = box(m, (0, 1.85, 0), 0.15, "#ff4d5e")
    elif kind == "scanner":
        box(m, (0, 0.6, 0), (0.3, 0.6, 0.3), "#94a3b8")
        ring = Entity(parent=m, position=Vec3(0, 1.1, 0))
        for k in range(10):
            a = k / 10 * math.tau
            box(ring, (math.cos(a) * 0.55, 0, math.sin(a) * 0.55), 0.12, color)
        m.spin = ring
    return m


def threat_model(parent, kind, cfg):
    m = Entity(parent=parent)
    s = cfg["size"]
    c = cfg["color"]
    if kind == "packet":
        m.body = box(m, (0, s, 0), s, c)
    elif kind == "malware":
        m.body = box(m, (0, s, 0), s, c)
        for sx, sz in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            box(m, (sx * s * 0.6, s, sz * s * 0.6), s * 0.35, "#ff4d5e")
    elif kind == "intruder":
        m.body = ball(m, (0, s, 0), (s, s * 1.5, s), c, 0.4)
    elif kind == "unknown":
        m.body = ball(m, (0, s, 0), s, c)
    else:
        m.body = box(m, (0, s, 0), s, c)
        box(m, (0, s, -s * 0.52), (s * 0.9, s * 0.2, 0.05), "#111827")
    m.hp_bar = box(m, (0, s * 2.1, 0), (s * 1.2, 0.07, 0.07), "#34d399")
    return m

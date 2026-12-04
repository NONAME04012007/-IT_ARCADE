"""3D hardware laboratory, procedural component models and the computer case."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from core.ui_manager import col
from games.hardware_hero.components import PARTS

CASE_CENTER = (3.2, 2.4, 7.0)
# slot -> (x, y) on the case front plane (z = CASE_Z), sized by the part's own bounding box
SLOT_XY = {"motherboard": (3.2, 2.6), "cpu": (2.55, 3.25), "ram": (3.85, 3.25), "gpu": (3.2, 2.3),
           "ssd": (2.55, 1.7), "psu": (3.2, 0.75), "fan": (3.2, 4.25)}
CASE_Z = 6.6
SHELF = {"cpu": (-5.0, 3.7), "ram": (-3.6, 3.7), "ssd": (-2.2, 3.7), "fan": (-0.8, 3.7), "hdd": (0.7, 3.7),
         "motherboard": (-4.0, 1.5), "gpu": (-0.6, 1.5), "psu": (2.6, 1.5)}


def build_part(parent, kind, pos=(0, 0, 0), scale=1.0):
    """Procedural model of one component. Returns (root, hitbox). Faces the camera (-z)."""
    r = Entity(parent=parent, position=Vec3(*pos), scale=scale)
    if kind == "cpu":
        box(r, (0, 0, 0), (0.7, 0.7, 0.06), "#15803d")
        box(r, (0, 0, -0.05), (0.46, 0.46, 0.05), "#cbd5e1")
        box(r, (0, 0, -0.085), (0.2, 0.2, 0.02), "#94a3b8")
        box(r, (-0.3, -0.3, -0.04), (0.07, 0.07, 0.02), "#fbbf24")
        for i in range(6):
            box(r, (-0.3 + i * 0.12, 0.34, 0.0), (0.05, 0.04, 0.05), "#fbbf24")
    elif kind == "ram":
        box(r, (0, 0, 0), (0.22, 1.0, 0.05), "#15803d")
        for i in range(4):
            box(r, (0, 0.33 - i * 0.22, -0.045), (0.18, 0.16, 0.04), "#111827")
        box(r, (0, -0.47, 0), (0.2, 0.05, 0.06), "#fbbf24")
        box(r, (0, 0.46, -0.05), (0.2, 0.06, 0.04), "#22d3ee")
    elif kind == "motherboard":
        box(r, (0, 0, 0), (2.6, 2.6, 0.08), "#0f3d2e")
        box(r, (-0.65, 0.65, -0.07), (0.8, 0.8, 0.07), "#94a3b8")           # CPU socket
        for i in range(2):
            box(r, (0.6 + i * 0.22, 0.65, -0.07), (0.1, 1.0, 0.07), "#111827")   # RAM slots
        box(r, (0, -0.1, -0.06), (2.0, 0.12, 0.06), "#1e293b")               # PCIe x16
        box(r, (-0.65, -0.7, -0.05), (0.9, 0.12, 0.05), "#475569")           # M.2
        for i in range(5):
            ball(r, (-1.1 + i * 0.22, 1.15, -0.08), (0.12, 0.12, 0.12), "#22d3ee")   # capacitors
        box(r, (-1.2, 0.0, -0.08), (0.2, 1.4, 0.1), "#64748b")               # I/O shield edge
        for i in range(6):
            box(r, (0.1 + i * 0.2, -1.0, -0.05), (0.12, 0.12, 0.04), "#fbbf24")  # headers
    elif kind == "gpu":
        box(r, (0, 0, 0), (2.0, 0.5, 0.26), "#111827")
        for x in (-0.5, 0.5):
            ball(r, (x, 0, -0.14), (0.42, 0.42, 0.06), "#1f2937")
            ball(r, (x, 0, -0.18), (0.14, 0.14, 0.04), "#22d3ee")
        box(r, (-1.0, 0, 0), (0.08, 0.6, 0.3), "#cbd5e1")
        box(r, (0, -0.27, -0.12), (1.9, 0.04, 0.04), "#a855f7")
        box(r, (0.2, -0.26, 0.15), (1.2, 0.05, 0.06), "#fbbf24")
    elif kind == "ssd":
        box(r, (0, 0, 0), (0.9, 0.3, 0.05), "#1e3a8a")
        box(r, (0.05, 0, -0.04), (0.6, 0.16, 0.02), "#e2e8f0")
        box(r, (-0.42, 0, 0), (0.06, 0.2, 0.05), "#fbbf24")
    elif kind == "hdd":
        box(r, (0, 0, 0), (1.0, 0.7, 0.22), "#94a3b8")
        ball(r, (-0.1, 0, -0.12), (0.5, 0.5, 0.04), "#1f2937")
        ball(r, (-0.1, 0, -0.15), (0.12, 0.12, 0.03), "#cbd5e1")
        box(r, (0.3, 0.1, -0.13), (0.4, 0.05, 0.03), "#cbd5e1", rotation=Vec3(0, 0, 25))
    elif kind == "psu":
        box(r, (0, 0, 0), (2.4, 0.9, 0.8), "#334155")
        ball(r, (-0.5, 0, -0.42), (0.7, 0.7, 0.05), "#0f172a")
        for i in range(3):
            box(r, (-0.5, -0.2 + i * 0.2, -0.46), (0.6, 0.03, 0.02), "#64748b")
        for i, c in enumerate(("#fbbf24", "#ff4d5e", "#0f172a", "#34d399")):
            box(r, (0.9, 0.3 - i * 0.2, -0.42), (0.35, 0.1, 0.1), c)
    elif kind == "fan":
        box(r, (0, 0, 0), (0.9, 0.9, 0.12), "#0f172a")
        ball(r, (0, 0, -0.07), (0.22, 0.22, 0.1), "#22d3ee")
        for a in (0, 120, 240):
            blade = Entity(parent=r, rotation=Vec3(0, 0, a))
            box(blade, (0.22, 0, -0.07), (0.4, 0.16, 0.03), "#475569")
    w, h, d = PARTS[kind]["size"]
    hit = Entity(parent=r, model="cube", scale=(w, h, max(d, 0.3)), color=col("#ffffff", 0.0), collider="box")
    return r, hit


class Lab:
    """Room, benches, shelving, case frame and ambient animation."""

    def __init__(self, root, with_case=False):
        self.root = Entity(parent=root)
        r = self.root
        self.t = 0.0
        box(r, (0, -0.2, 8), (40, 0.4, 28), "#0c1f26")
        for i in range(-9, 10):
            box(r, (i * 2, 0.02, 8), (0.04, 0.02, 28), "#0e7490", 0.55)
        box(r, (0, 6, 14), (40, 14, 0.4), "#0a1a22")
        for x in range(-16, 17, 4):                                          # wall light panels
            box(r, (x, 7.5, 13.7), (2.2, 3.5, 0.1), "#34d399", 0.35)
        box(r, (-1.2, 2.6, 9.5), (13, 0.3, 2.2), "#0f2a33")                  # shelf wall
        box(r, (-1.2, 0.2, 9.5), (13, 0.3, 2.2), "#0f2a33")
        box(r, (-1.0, 0.8, 5.2), (12, 0.3, 2.4), "#16303a")                  # repair bench
        for sx in (-6.8, 4.8):
            box(r, (sx, 0.4, 5.2), (0.3, 0.8, 2.2), "#0f2a33")
        self.case = None
        if with_case:
            self._build_case()
        # ambient sparks
        self.lights = [ball(r, (-8 + i * 2.4, 9.5, 8), 0.25, "#34d399") for i in range(8)]

    def _build_case(self):
        r = self.root
        cx, cy, cz = CASE_CENTER
        c = Entity(parent=r)
        edge = "#475569"
        box(c, (cx, cy + 2.3, cz), (4.6, 0.12, 1.6), edge)
        box(c, (cx, cy - 2.25, cz), (4.6, 0.12, 1.6), edge)
        box(c, (cx - 2.3, cy, cz), (0.12, 4.6, 1.6), edge)
        box(c, (cx + 2.3, cy, cz), (0.12, 4.6, 1.6), edge)
        box(c, (cx, cy, cz + 0.8), (4.6, 4.6, 0.08), "#1e293b")              # back plate
        # glass side that fades in when the build is complete
        self.screen = box(c, (cx, cy, cz - 0.9), (4.0, 2.2, 0.05), "#0f172a", 0.0)
        self.case = c

    def glow_complete(self):
        """Final restored-computer scene: lit panel + green lights."""
        if self.screen is not None:
            self.screen.color = col("#34d399", 0.55)
        for l in self.lights:
            l.color = col("#fbbf24")

    def update(self, dt):
        self.t += dt
        for i, l in enumerate(self.lights):
            l.y = 9.5 + math.sin(self.t * 2 + i) * 0.3

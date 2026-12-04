"""3D vault: five chambers with sliding doors, lock indicators, rotating dials and floating keys."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from core.ui_manager import col

SPACING = 60.0
ACCENTS = ["#fbbf24", "#22d3ee", "#a855f7", "#34d399", "#ff4d5e"]


class Chamber:
    def __init__(self, root, index):
        self.index = index
        self.x0 = index * SPACING
        self.accent = ACCENTS[index]
        x0, a = self.x0, self.accent
        r = self.root = Entity(parent=root)
        box(r, (x0, -0.2, 10), (34, 0.4, 30), "#0a1124")
        for i in range(-8, 9):
            box(r, (x0 + i * 2, 0.02, 10), (0.04, 0.02, 30), a, 0.35)
        box(r, (x0, 6, 18.5), (34, 14, 0.5), "#0b1430")
        for sx in (-17, 17):
            box(r, (x0 + sx, 6, 10), (0.5, 14, 30), "#0b1430")
        # door: two halves that slide apart
        self.left = box(r, (x0 - 1.6, 3.3, 17.6), (3.2, 6.6, 0.8), "#1e293b")
        self.right = box(r, (x0 + 1.6, 3.3, 17.6), (3.2, 6.6, 0.8), "#1e293b")
        for s in (self.left, self.right):
            box(s, (0, 0, -0.55), (0.9, 0.9, 0.3), a, 0.9)
        self.door_open = 0.0
        self.door_target = 0.0
        for k in range(24):                                              # circular frame
            ang = k / 24 * math.tau
            box(r, (x0 + math.cos(ang) * 4.6, 3.3 + math.sin(ang) * 4.6 * 0.9, 17.9), 0.35, a, 0.85)
        self.dial = Entity(parent=r, position=Vec3(x0, 3.3, 17.0))
        for k in range(12):
            ang = k / 12 * math.tau
            box(self.dial, (math.cos(ang) * 3.4, math.sin(ang) * 3.4, 0), (0.25, 0.6, 0.15), a, 0.8)
        self.locks = [ball(r, (x0 - 4 + k * 2, 8.6, 17.5), 0.7, "#475569") for k in range(5)]
        self.keys = []
        for k in range(7):
            e = Entity(parent=r, position=Vec3(x0 + math.cos(k) * 7, 2.5 + (k % 3), 8 + math.sin(k * 1.7) * 3))
            box(e, (0, 0, 0), 0.6, a, 0.9, rotation=Vec3(45, 45, 0))
            self.keys.append((e, k))
        if index == 4:
            self.core = ball(r, (x0, 8, 12), 2.4, "#ffffff", 0.9)
        self.t = 0.0

    def set_progress(self, done, total):
        n = len(self.locks)
        for i, l in enumerate(self.locks):
            lit = total and i < round(done / total * n)
            l.color = col("#34d399" if lit else "#475569")

    def update(self, dt):
        self.t += dt
        self.dial.rotation_z += 25 * dt * (1 if self.door_target == 0 else 4)
        self.door_open += (self.door_target - self.door_open) * min(1.0, dt * 2)
        self.left.x = self.x0 - 1.6 - 2.0 * self.door_open
        self.right.x = self.x0 + 1.6 + 2.0 * self.door_open
        for e, k in self.keys:
            e.rotation_y += 60 * dt
            e.y = 2.5 + (k % 3) + math.sin(self.t * 1.5 + k) * 0.4


class Vault:
    def __init__(self, root):
        self.chambers = [Chamber(root, i) for i in range(5)]

    def camera_pos(self, level_index):
        return Vec3(self.chambers[level_index].x0 + 3.4, 3.4, 3.0)

    def update(self, dt):
        for c in self.chambers:
            c.update(dt)

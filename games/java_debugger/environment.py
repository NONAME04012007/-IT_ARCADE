"""3D debugging lab: desk, monitors and floating bugs that turn green as bugs are fixed."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from core.ui_manager import col


class Lab:
    def __init__(self, root, bug_count=5):
        r = self.root = Entity(parent=root)
        box(r, (0, -0.5, 8), (40, 0.4, 30), "#0b0618")
        box(r, (0, 7, 20), (40, 16, 0.5), "#120a24")
        for x in range(-16, 17, 4):
            box(r, (x, 0.0, 8), (0.05, 0.02, 30), "#a855f7", 0.3)
        for i, x in enumerate((-12, -6, 6, 12)):
            box(r, (x, 5, 19), (4.5, 3, 0.2), "#a855f7", 0.35)
            for k in range(4):
                box(r, (x - 1.6, 4.0 + k * 0.5, 18.8), (1.2 + (k * 7 + i) % 3 * 0.5, 0.12, 0.05), "#22d3ee", 0.6)
        box(r, (0, 1.2, 12), (14, 0.3, 4), "#1e1b4b")
        box(r, (0, 3.4, 14), (6, 4, 0.2), "#0b1430")
        self.bugs = []
        for k in range(bug_count):
            e = Entity(parent=r, position=Vec3(-8 + k * 4, 6.5, 10))
            ball(e, (0, 0, 0), 0.9, "#ff4d5e", 0.95)
            for s in (-1, 1):
                box(e, (s * 0.7, 0, 0), (0.6, 0.1, 0.1), "#ff4d5e", 0.9)
            self.bugs.append(e)
        self.fixed = 0
        self.t = 0.0

    def set_fixed(self, n):
        self.fixed = n
        for i, b in enumerate(self.bugs):
            if i < n:
                for c in b.children:
                    c.color = col("#34d399", 0.9)

    def update(self, dt):
        self.t += dt
        for i, b in enumerate(self.bugs):
            b.y = 6.5 + math.sin(self.t * 1.5 + i) * 0.5
            b.rotation_y += 40 * dt

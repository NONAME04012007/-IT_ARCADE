"""TECH-01 (the technician robot) and SPARK (floating diagnostic drone)."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box


class Tech01(Entity):
    def __init__(self, parent, position=(-8, 0, 4)):
        super().__init__(parent=parent, position=Vec3(*position))
        self.t = 0.0
        box(self, (0, 1.4, 0), (0.9, 1.3, 0.6), "#e2e8f0")
        box(self, (0, 1.4, -0.31), (0.5, 0.4, 0.05), "#34d399")
        self.head = Entity(parent=self, position=Vec3(0, 2.4, 0))
        box(self.head, (0, 0, 0), (0.8, 0.7, 0.7), "#cbd5e1")
        for sx in (-0.2, 0.2):
            ball(self.head, (sx, 0.05, -0.36), 0.16, "#22d3ee")
        for sx in (-0.2, 0.2):
            box(self, (sx, 0.45, 0), (0.28, 0.9, 0.3), "#94a3b8")
        box(self, (-0.6, 1.5, 0), (0.22, 0.9, 0.22), "#94a3b8")
        self.arm = Entity(parent=self, position=Vec3(0.6, 1.9, 0))
        box(self.arm, (0, -0.4, 0), (0.22, 0.8, 0.22), "#94a3b8")
        box(self.arm, (0, -0.9, -0.1), (0.5, 0.16, 0.16), "#fbbf24")          # wrench head

    def update(self):
        from ursina import time as utime
        self.t += utime.dt
        self.arm.rotation_z = math.sin(self.t * 2) * 12
        self.head.rotation_y = math.sin(self.t * 0.7) * 15


class Spark(Entity):
    """Floating drone that bobs and orbits; its ring spins."""

    def __init__(self, parent, position=(-3, 4.5, 3)):
        super().__init__(parent=parent, position=Vec3(*position))
        self.base = Vec3(*position)
        self.t = 0.0
        ball(self, (0, 0, 0), 0.7, "#fbbf24")
        ball(self, (0, 0.05, -0.33), 0.22, "#0f172a")
        ball(self, (0, 0.05, -0.43), 0.1, "#22d3ee")
        self.ring = Entity(parent=self)
        for i in range(10):
            a = i / 10 * math.tau
            box(self.ring, (math.cos(a) * 0.6, 0, math.sin(a) * 0.6), 0.09, "#34d399")

    def update(self):
        from ursina import time as utime
        self.t += utime.dt
        self.y = self.base.y + math.sin(self.t * 2.2) * 0.3
        self.x = self.base.x + math.sin(self.t * 0.8) * 0.8
        self.ring.rotation_y += 120 * utime.dt

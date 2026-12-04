"""DETECTIVE BYTE: a robot detective with a holographic magnifying glass (procedural model)."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box


class DetectiveByte(Entity):
    def __init__(self, parent, position=(-3, 0, 4)):
        super().__init__(parent=parent, position=Vec3(*position))
        self.t = 0.0
        box(self, (0, 1.4, 0), (0.9, 1.3, 0.6), "#e2e8f0")                 # torso
        box(self, (0, 1.4, -0.31), (0.5, 0.5, 0.05), "#3b82f6")             # chest panel
        self.head = Entity(parent=self, position=Vec3(0, 2.4, 0))
        box(self.head, (0, 0, 0), (0.8, 0.7, 0.7), "#cbd5e1")
        for sx in (-0.2, 0.2):
            ball(self.head, (sx, 0.05, -0.36), 0.16, "#22d3ee")             # eyes
        box(self.head, (0, 0.5, 0), (0.9, 0.12, 0.8), "#1e293b")            # detective hat brim
        box(self.head, (0, 0.65, 0), (0.6, 0.25, 0.55), "#1e293b")
        for sx in (-0.2, 0.2):
            box(self, (sx, 0.45, 0), (0.28, 0.9, 0.3), "#94a3b8")           # legs
        box(self, (-0.6, 1.5, 0), (0.22, 0.9, 0.22), "#94a3b8")             # left arm
        self.arm = Entity(parent=self, position=Vec3(0.6, 1.9, 0))          # right arm raised
        box(self.arm, (0, -0.4, -0.25), (0.22, 0.8, 0.22), "#94a3b8", rotation=Vec3(-50, 0, 0))
        self.lens = Entity(parent=self.arm, position=Vec3(0, -0.5, -0.8))
        ball(self.lens, (0, 0, 0), (0.7, 0.7, 0.06), "#22d3ee", 0.45)       # glass
        for i in range(12):                                                 # ring
            a = i / 12 * math.tau
            box(self.lens, (math.cos(a) * 0.37, math.sin(a) * 0.37, 0), 0.08, "#fbbf24")
        box(self.lens, (0.3, -0.5, 0), (0.07, 0.5, 0.07), "#fbbf24", rotation=Vec3(0, 0, 30))

    def update(self):
        from ursina import time as utime
        self.t += utime.dt
        self.head.rotation_y = math.sin(self.t * 0.8) * 20
        self.arm.rotation_z = math.sin(self.t * 1.5) * 6

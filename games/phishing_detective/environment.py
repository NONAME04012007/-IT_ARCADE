"""3D investigation headquarters: holographic screens, evidence board, desks, warning lights."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box


class Headquarters:
    def __init__(self, root):
        self.root = Entity(parent=root)
        r = self.root
        box(r, (0, -0.2, 8), (34, 0.4, 30), "#0b1230")                      # floor
        for i in range(-8, 9):                                              # glowing floor grid
            box(r, (i * 2, 0.02, 8), (0.04, 0.02, 30), "#1d4ed8", 0.6)
        for j in range(-2, 8):
            box(r, (0, 0.02, j * 3 + 3), (34, 0.02, 0.04), "#1d4ed8", 0.6)
        box(r, (0, 5.5, 14), (34, 12, 0.4), "#0a1030")                      # back wall
        for sx in (-17, 17):
            box(r, (sx, 5.5, 8), (0.4, 12, 30), "#0a1030")
        for i in range(-7, 8, 2):                                           # blue wall light strips
            box(r, (i * 2, 9.5, 13.7), (0.25, 3.0, 0.1), "#22d3ee", 0.8)
        # evidence board
        box(r, (6.5, 4.2, 13.5), (9, 5.2, 0.2), "#1a1030")
        box(r, (6.5, 4.2, 13.38), (9.3, 5.5, 0.1), "#a855f7", 0.7)
        self.pins = []
        for i in range(8):
            px, py = 3.3 + (i % 4) * 1.9, 5.4 - (i // 4) * 2.0
            self.pins.append(ball(r, (px, py, 13.2), 0.28, "#475569"))
            box(r, (px, py - 0.5, 13.3), (1.2, 0.7, 0.04), "#e2e8f0", 0.8)    # note cards
        for i in range(7):                                                  # strings between pins
            a, b = self.pins[i].position, self.pins[i + 1].position
            mid = (a + b) / 2
            box(r, (mid.x, mid.y, 13.15), (max(0.05, abs(a.x - b.x)), 0.04, 0.04), "#ff4d5e", 0.8)
        # holographic screens
        self.screens = []
        for i, x in enumerate((-9, -5.5, -2)):
            s = box(r, (x, 4.0, 11), (3.0, 2.0, 0.08), "#22d3ee", 0.35)
            box(r, (x, 4.0, 11.05), (3.2, 2.2, 0.05), "#3b82f6", 0.5)
            self.screens.append(s)
            for k in range(4):
                box(r, (x - 0.8 + 0.1, 4.6 - k * 0.45, 10.95), (1.8 - k * 0.25, 0.12, 0.03), "#ffffff", 0.7)
        # desks
        for x in (-9, 9):
            box(r, (x, 0.9, 5), (4, 0.2, 2), "#1e293b")
            for dx in (-1.8, 1.8):
                box(r, (x + dx, 0.45, 5), (0.2, 0.9, 1.8), "#0f172a")
            box(r, (x, 1.8, 5.8), (2, 1.3, 0.1), "#22d3ee", 0.5)
        # central hologram table with a spinning envelope
        box(r, (0, 0.5, 6), (3, 1.0, 3), "#16306a")
        box(r, (0, 1.05, 6), (3.2, 0.1, 3.2), "#22d3ee", 0.8)
        self.envelope = Entity(parent=r, position=Vec3(0, 2.6, 6))
        self.env_body = box(self.envelope, (0, 0, 0), (1.8, 1.2, 0.12), "#e2e8f0", 0.9)
        self.flap_l = box(self.envelope, (-0.45, 0.2, -0.08), (1.1, 0.1, 0.08), "#22d3ee", rotation=Vec3(0, 0, -30))
        self.flap_r = box(self.envelope, (0.45, 0.2, -0.08), (1.1, 0.1, 0.08), "#22d3ee", rotation=Vec3(0, 0, 30))
        # red warning lights
        self.warn = [ball(r, (x, 10.5, 9), 0.4, "#ff4d5e") for x in (-12, -4, 4, 12)]
        self.t = 0.0

    def set_envelope_state(self, state):
        """state: 'neutral' | 'safe' | 'threat'."""
        c = {"neutral": "#e2e8f0", "safe": "#34d399", "threat": "#ff4d5e"}[state]
        from core.ui_manager import col
        self.env_body.color = col(c, 0.9)

    def light_pins(self, n):
        from core.ui_manager import col
        for i, p in enumerate(self.pins):
            p.color = col("#fbbf24" if i < n else "#475569")

    def update(self, dt):
        self.t += dt
        self.envelope.rotation_y += 60 * dt
        self.envelope.y = 2.6 + math.sin(self.t * 2) * 0.15
        for i, w in enumerate(self.warn):
            s = 0.3 + 0.15 * (1 + math.sin(self.t * 4 + i)) / 2
            w.scale = s

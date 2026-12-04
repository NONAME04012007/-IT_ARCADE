"""PATCH-07: compact white robot with cyan eyes, built from primitives and animated procedurally."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from games.bug_hunter.capture_net import NetVisual

WALK_SPEED, RUN_SPEED, TURN_RATE = 6.0, 9.5, 14.0
RADIUS = 0.55


def angle_diff(a, b):
    """Shortest signed difference b - a in degrees."""
    return (b - a + 180) % 360 - 180


class Patch07(Entity):
    """States: idle, walk, run, catch, celebrate. `facing` is the heading in degrees."""

    def __init__(self, position=(0, 0, 0)):
        super().__init__(position=Vec3(*position))
        self.facing = 0.0
        self.state = "idle"
        self.t = 0.0
        self.catch_t = 0.0
        self.mission_done = False
        self.model_root = Entity(parent=self)
        m = self.model_root
        self.torso = box(m, (0, 0.95, 0), (0.7, 0.8, 0.45), "#e8eef8")
        box(m, (0, 0.95, -0.24), (0.4, 0.3, 0.05), "#3b82f6")       # energy core
        self.head = Entity(parent=m, position=Vec3(0, 1.62, 0))
        box(self.head, (0, 0, 0), (0.55, 0.45, 0.45), "#f4f7ff")
        for sx in (-1, 1):
            ball(self.head, (sx * 0.14, 0.03, 0.24), 0.14, "#22d3ee")
        box(self.head, (0, 0.3, 0), (0.06, 0.2, 0.06), "#9fb3d9")
        ball(self.head, (0, 0.43, 0), 0.1, "#22d3ee")
        self.arms, self.legs = [], []
        for sx in (-1, 1):
            arm = Entity(parent=m, position=Vec3(sx * 0.48, 1.25, 0))
            box(arm, (0, -0.35, 0), (0.2, 0.7, 0.2), "#cbd5e1")
            box(arm, (0, -0.72, 0), (0.24, 0.16, 0.24), "#3b82f6")
            self.arms.append(arm)
            leg = Entity(parent=m, position=Vec3(sx * 0.2, 0.55, 0))
            box(leg, (0, -0.25, 0), (0.24, 0.55, 0.26), "#cbd5e1")
            box(leg, (0, -0.55, 0.05), (0.3, 0.12, 0.4), "#3b82f6")
            self.legs.append(leg)
        self.net_visual = NetVisual(self)

    # ---- state -----------------------------------------------------------------
    def start_catch(self):
        self.state = "catch"
        self.catch_t = 0.0

    def celebrate(self):
        self.mission_done = True
        self.state = "celebrate"

    def turn_toward(self, target_deg, dt):
        d = angle_diff(self.facing, target_deg)
        self.facing += max(-TURN_RATE * 60 * dt, min(TURN_RATE * 60 * dt, d * min(1.0, TURN_RATE * dt)))
        self.rotation_y = self.facing

    def snap_facing(self, deg):
        self.facing = deg
        self.rotation_y = deg

    def animate_frame(self, dt, moving, running, net):
        self.t += dt
        self.net_visual.update(net)
        if self.mission_done:
            self.state = "celebrate"
        elif net.phase != "idle":
            self.state = "catch"
        else:
            self.state = ("run" if running else "walk") if moving else "idle"
        s = self.state
        if s in ("walk", "run"):
            f = 11 if s == "run" else 7
            amp = 38 if s == "run" else 28
            sw = math.sin(self.t * f)
            self.legs[0].rotation_x, self.legs[1].rotation_x = sw * amp, -sw * amp
            self.arms[0].rotation_x, self.arms[1].rotation_x = -sw * amp, sw * amp
            self.model_root.y = abs(math.sin(self.t * f)) * 0.07
            self.model_root.rotation_x = 8 if s == "run" else 0
        elif s == "catch":
            k = net.reach / 3.6
            for a in self.arms:
                a.rotation_x = -80 - 20 * k
            self.model_root.rotation_x = 10 * k
        elif s == "celebrate":
            self.model_root.y = abs(math.sin(self.t * 6)) * 0.5
            self.arms[0].rotation_z = 150 + math.sin(self.t * 10) * 15
            self.arms[1].rotation_z = -150 - math.sin(self.t * 10) * 15
            self.rotation_y += 180 * dt
        else:   # idle: gentle bob
            self.model_root.y = math.sin(self.t * 2) * 0.03
            self.model_root.rotation_x = 0
            for p in self.legs + self.arms:
                p.rotation_x = p.rotation_x * 0.8
                p.rotation_z = 0
            self.head.rotation_y = math.sin(self.t * 1.3) * 10

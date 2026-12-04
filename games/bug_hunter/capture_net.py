"""Quantum Capture Net: timing state machine, hit geometry and the visible net.

The visible net is drawn from exactly the same rectangle that the hit test uses,
so what the player sees is what captures bugs.
"""
import math

NET_NEAR = 0.5       # detection starts this far in front of the player
NET_MAX_REACH = 3.6
NET_HALF_WIDTH = 1.4
NET_HEIGHT = 2.2     # bugs higher than this (hopping) are out of reach
T_EXPAND, T_HOLD, T_RETRACT, COOLDOWN = 0.14, 0.14, 0.20, 0.55


def facing_vectors(facing_deg):
    a = math.radians(facing_deg)
    return (math.sin(a), math.cos(a)), (math.cos(a), -math.sin(a))   # forward, right (x, z)


class NetState:
    def __init__(self):
        self.phase = "idle"     # idle -> expand -> hold -> retract -> idle
        self.t = 0.0
        self.cooldown = 0.0

    def trigger(self):
        """Start a swing. False while the net is busy or cooling down."""
        if self.phase != "idle" or self.cooldown > 0:
            return False
        self.phase, self.t = "expand", 0.0
        return True

    def update(self, dt):
        if self.cooldown > 0:
            self.cooldown = max(0.0, self.cooldown - dt)
        if self.phase == "idle":
            return
        self.t += dt
        limits = {"expand": T_EXPAND, "hold": T_HOLD, "retract": T_RETRACT}
        nxt = {"expand": "hold", "hold": "retract", "retract": "idle"}
        while self.phase != "idle" and self.t >= limits[self.phase]:
            self.t -= limits[self.phase]
            self.phase = nxt[self.phase]
            if self.phase == "idle":
                self.t = 0.0
                self.cooldown = COOLDOWN

    @property
    def reach(self):
        if self.phase == "expand":
            k = self.t / T_EXPAND
        elif self.phase == "hold":
            k = 1.0
        elif self.phase == "retract":
            k = 1.0 - self.t / T_RETRACT
        else:
            k = 0.0
        return NET_NEAR + (NET_MAX_REACH - NET_NEAR) * max(0.0, min(1.0, k))

    @property
    def active(self):
        """Detection area is live while the net is expanding or held out."""
        return self.phase in ("expand", "hold")

    def rect(self):
        """(near, far, half_width) of the current net area, in player-local metres."""
        return NET_NEAR, self.reach, NET_HALF_WIDTH

    def hits(self, origin_xz, facing_deg, target_xz, target_radius=0.5, target_height=0.0):
        if not self.active or target_height > NET_HEIGHT:
            return False
        (fx, fz), (rx, rz) = facing_vectors(facing_deg)
        dx, dz = target_xz[0] - origin_xz[0], target_xz[1] - origin_xz[1]
        fwd = dx * fx + dz * fz
        side = dx * rx + dz * rz
        near, far, half = self.rect()
        return (near - target_radius <= fwd <= far + target_radius
                and abs(side) <= half + target_radius)


class NetVisual:
    """Translucent energy net; scale follows NetState.rect() each frame."""

    def __init__(self, parent):
        from ursina import Entity, Vec3
        from core.ui_manager import col
        self.holder = Entity(parent=parent)
        self.holder.enabled = False
        self.sheet = Entity(parent=self.holder, model="cube", color=col("#22d3ee", 0.35))
        self.rim = Entity(parent=self.holder, model="cube", color=col("#ffffff", 0.7))
        self.handle = Entity(parent=self.holder, model="cube", color=col("#9fb3d9"))
        self._Vec3 = Vec3

    def update(self, net):
        V = self._Vec3
        self.holder.enabled = net.phase != "idle"
        if not self.holder.enabled:
            return
        near, far, half = net.rect()
        length = max(0.05, far - near)
        self.sheet.position = V(0, 1.0, near + length / 2)
        self.sheet.scale = V(half * 2, NET_HEIGHT * 0.9, length)
        self.rim.position = V(0, 1.0, far)
        self.rim.scale = V(half * 2, NET_HEIGHT * 0.9 + 0.08, 0.08)
        self.handle.position = V(0, 0.9, near / 2)
        self.handle.scale = V(0.08, 0.08, near)

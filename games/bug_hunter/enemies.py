"""Glitch bugs: five variations with distinct movement behaviour and 3D bodies."""
import math
import random

from ursina import Entity, Vec3, destroy

from core.fx import ball, box
from core.ui_manager import col

BUG_TYPES = {
    "basic":   dict(points=10, speed=2.2, hp=1, radius=0.55, size=0.9, color="#22d3ee", label="Basic Bug"),
    "speed":   dict(points=15, speed=4.4, hp=1, radius=0.5, size=0.75, color="#fbbf24", label="Speed Bug"),
    "hopper":  dict(points=20, speed=2.8, hp=1, radius=0.55, size=0.9, color="#34d399", label="Hopper Bug"),
    "armored": dict(points=25, speed=2.0, hp=2, radius=0.7, size=1.2, color="#9fb3d9", label="Armored Bug"),
    "elite":   dict(points=40, speed=3.4, hp=3, radius=0.75, size=1.3, color="#ef4444", label="Elite Bug"),
}
FLEE_RADIUS = 5.0
HOP_HEIGHT = 1.6


class Bug(Entity):
    """One enemy. Movement is pure maths in advance(); the body is built from cubes/spheres."""

    def __init__(self, bug_type, position, arena, speed_mult=1.0, rng=random):
        super().__init__(position=Vec3(*position))
        cfg = BUG_TYPES[bug_type]
        self.kind = bug_type
        self.cfg = cfg
        self.rng = rng
        self.arena = arena
        self.speed = cfg["speed"] * speed_mult
        self.hp = cfg["hp"]
        self.radius = cfg["radius"]
        self.state = "run"          # run | stunned | captured | escaped
        self.scored = False         # guards against duplicate scoring
        self.stun = 0.0
        self.anim_t = rng.uniform(0, 6)
        self.hop_timer = rng.uniform(0.5, 1.2)
        self.hop_v = 0.0
        self.blink_timer = rng.uniform(1.8, 3.0)
        self.height = 0.0
        self.capture_t = 0.0
        self.exit = self._pick_exit()
        self.wobble = rng.uniform(0, 6.28)
        self._build_body()

    # ---- body ---------------------------------------------------------------
    def _build_body(self):
        s, c = self.cfg["size"], self.cfg["color"]
        self.body = Entity(parent=self)
        self.shell = ball(self.body, (0, 0.5 * s, 0), Vec3(0.9 * s, 0.6 * s, 1.1 * s), c)
        ball(self.body, (0, 0.55 * s, 0.55 * s), 0.4 * s, "#a855f7")
        for sx in (-1, 1):
            ball(self.body, (sx * 0.12 * s, 0.65 * s, 0.78 * s), 0.12 * s, "#ffffff")
            for z in (-0.3, 0.0, 0.3):
                box(self.body, (sx * 0.5 * s, 0.15 * s, z * s), (0.4 * s, 0.05, 0.06), "#9fb3d9",
                    rotation=Vec3(0, 0, sx * 25))
        if self.kind == "armored":
            box(self.body, (0, 0.85 * s, -0.1), (0.95 * s, 0.2 * s, 0.9 * s), "#cbd5e1")
        if self.kind == "elite":
            for sx in (-1, 1):
                box(self.body, (sx * 0.3 * s, 0.95 * s, 0.4 * s), (0.08, 0.35 * s, 0.08), "#ffffff")
        if self.kind == "hopper":
            box(self.body, (0, 0.05, -0.1), (0.2, 0.3, 0.2), "#34d399")

    def _pick_exit(self):
        a = self.arena
        side = self.rng.choice("NSEW")
        t = self.rng.uniform(-a * 0.8, a * 0.8)
        return {"N": (t, a), "S": (t, -a), "E": (a, t), "W": (-a, t)}[side]

    # ---- behaviour -----------------------------------------------------------
    def advance(self, dt, player_xz, obstacles):
        """Move one frame. Returns 'escaped' when the bug reaches the sector edge."""
        self.anim_t += dt
        if self.state == "captured":
            self.capture_t += dt
            k = max(0.0, 1.0 - self.capture_t / 0.35)
            self.body.scale = Vec3(k, k, k)
            self.body.rotation_y += 900 * dt
            self.y += dt * 4
            return None
        if self.state == "escaped":
            return None
        if self.stun > 0:
            self.stun -= dt
            self.body.rotation_z = math.sin(self.anim_t * 40) * 12
            if self.stun <= 0:
                self.body.rotation_z = 0
            return None
        x, z = self.x, self.z
        gx, gz = self.exit[0] - x, self.exit[1] - z
        d = math.hypot(gx, gz) or 1.0
        vx, vz = gx / d, gz / d
        px, pz = x - player_xz[0], z - player_xz[1]
        pd = math.hypot(px, pz)
        if pd < FLEE_RADIUS and pd > 0.01:       # run away from the player, still heading outward
            k = (FLEE_RADIUS - pd) / FLEE_RADIUS
            vx += px / pd * k * 1.2
            vz += pz / pd * k * 1.2
        vx += math.sin(self.anim_t * 2.3 + self.wobble) * 0.35   # wobble
        n = math.hypot(vx, vz) or 1.0
        vx, vz = vx / n, vz / n
        speed = self.speed
        if self.kind == "hopper":
            self._hop(dt)
            speed *= 1.0 if self.height > 0 else 0.35
        if self.kind == "elite":
            self.blink_timer -= dt
            if self.blink_timer <= 0:
                self.blink_timer = self.rng.uniform(2.0, 3.2)
                self.x += vx * 3.0
                self.z += vz * 3.0
        self.x += vx * speed * dt
        self.z += vz * speed * dt
        self.x, self.z = resolve_obstacles(self.x, self.z, self.radius, obstacles)
        self.body.rotation_y = math.degrees(math.atan2(vx, vz))
        self.body.y = self.height + abs(math.sin(self.anim_t * 8)) * 0.08
        a = self.arena
        if abs(self.x) >= a or abs(self.z) >= a:
            self.state = "escaped"
            return "escaped"
        return None

    def _hop(self, dt):
        if self.height <= 0 and self.hop_v <= 0:
            self.hop_timer -= dt
            if self.hop_timer <= 0:
                self.hop_v = 7.0
                self.hop_timer = self.rng.uniform(0.9, 1.6)
        if self.hop_v != 0 or self.height > 0:
            self.hop_v -= 18 * dt
            self.height = max(0.0, min(HOP_HEIGHT, self.height + self.hop_v * dt))
            if self.height <= 0:
                self.hop_v = 0.0

    def take_hit(self):
        """Net contact. Returns True when this hit captures the bug."""
        if self.state != "run" and self.state != "stunned":
            return False
        self.hp -= 1
        if self.hp <= 0:
            self.state = "captured"
            self.capture_t = 0.0
            return True
        self.stun = 0.6
        self.state = "run"
        self.shell.color = col("#ffffff")
        return False


def resolve_obstacles(x, z, radius, obstacles):
    """Push a circle out of axis-aligned boxes. obstacles: (cx, cz, half_w, half_d)."""
    for cx, cz, hw, hd in obstacles:
        nx = max(cx - hw, min(x, cx + hw))
        nz = max(cz - hd, min(z, cz + hd))
        dx, dz = x - nx, z - nz
        dist = math.hypot(dx, dz)
        if dist < radius:
            if dist > 1e-6:
                x, z = nx + dx / dist * radius, nz + dz / dist * radius
            else:   # centre inside the box: push out through the nearest face
                ox, oz = hw - abs(x - cx), hd - abs(z - cz)
                if ox < oz:
                    x = cx + math.copysign(hw + radius, x - cx)
                else:
                    z = cz + math.copysign(hd + radius, z - cz)
    return x, z

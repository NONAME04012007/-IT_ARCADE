"""Threat units (fictional indicators) and their paths. Pure Python."""
import math

THREAT_TYPES = {
    "packet":    dict(name="Suspicious Packet", hp=30, speed=1.7, leak=8, stealth=False, color="#ff4d5e", size=0.45),
    "malware":   dict(name="Malware Indicator", hp=85, speed=1.1, leak=14, stealth=False, color="#a855f7", size=0.65),
    "intruder":  dict(name="Unauthorized Access", hp=45, speed=1.5, leak=12, stealth=True, color="#fbbf24", size=0.5),
    "unknown":   dict(name="Unknown Connection", hp=35, speed=2.7, leak=10, stealth=False, color="#38bdf8", size=0.45),
    "integrity": dict(name="Data Integrity Alert", hp=150, speed=0.9, leak=25, stealth=False, color="#f97316", size=0.85),
}
UNLOCKED = {1: ["packet"], 2: ["packet", "malware"], 3: ["packet", "malware", "intruder"],
            4: ["packet", "malware", "intruder", "unknown"],
            5: ["packet", "malware", "intruder", "unknown", "integrity"]}
KILL_ENERGY = 8


class Path:
    def __init__(self, points, node_index):
        self.points = [tuple(p) for p in points]
        self.node_index = node_index
        self.seg = []
        total = 0.0
        for a, b in zip(self.points, self.points[1:]):
            d = math.dist(a, b)
            self.seg.append((total, d))
            total += d
        self.total = total

    def pos_at(self, dist):
        dist = max(0.0, min(self.total, dist))
        for (start, length), a, b in zip(self.seg, self.points, self.points[1:]):
            if dist <= start + length:
                t = (dist - start) / length if length else 0.0
                return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        return self.points[-1]


class Threat:
    def __init__(self, kind, path, speed_mult=1.0):
        cfg = THREAT_TYPES[kind]
        self.kind, self.cfg, self.path = kind, cfg, path
        self.speed = cfg["speed"] * speed_mult
        self.hp = self.max_hp = cfg["hp"]
        self.dist = 0.0
        self.slow = 1.0          # per-frame slow factor set by Filter towers
        self.reveal_t = 0.0      # > 0 while a detector can see it
        self.alive = True
        self.leaked = False
        self.scored = False

    @property
    def visible(self):
        return (not self.cfg["stealth"]) or self.reveal_t > 0

    @property
    def pos(self):
        return self.path.pos_at(self.dist)

    @property
    def progress(self):
        return self.dist / self.path.total if self.path.total else 1.0

    def step(self, dt):
        self.reveal_t = max(0.0, self.reveal_t - dt)
        self.dist += self.speed * self.slow * dt
        self.slow = 1.0
        if self.dist >= self.path.total:
            self.alive, self.leaked = False, True

    def damage(self, amount):
        """Returns True if this hit killed the threat."""
        if not self.alive:
            return False
        self.hp -= amount
        if self.hp <= 0:
            self.alive = False
            return True
        return False

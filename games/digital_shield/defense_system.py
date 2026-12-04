"""Digital Shield rules: grid, towers, energy, node shields, integrity, waves. Pure Python."""
import math
import random

from games.digital_shield.threats import KILL_ENERGY, UNLOCKED, Path, Threat

TILE, COLS, ROWS = 1.3, 12, 8

TOWERS = {
    "firewall": dict(name="Firewall Tower", cost=50, range=3.6, dmg=18, cd=0.7, color="#ff6a3d",
                     desc="Blocks suspicious traffic with steady damage."),
    "filter": dict(name="Filter Tower", cost=40, range=3.4, dmg=5, cd=0.6, slow=0.5, reveals=True, color="#22d3ee",
                   desc="Slows traffic and reveals stealthy unauthorized connections."),
    "shield": dict(name="Shield Generator", cost=70, range=3.0, color="#3b82f6",
                   desc="Shields nearby server nodes so leaks are absorbed."),
    "monitor": dict(name="Monitoring Station", cost=60, range=4.4, buff=1.3, reveals=True, color="#a855f7",
                    desc="Detects incoming threats and boosts nearby towers by 30%."),
    "scanner": dict(name="Security Scanner", cost=90, range=5.0, pulse_dmg=14, pulse_cd=5.0, reveals=True,
                    color="#fbbf24", desc="Periodically scans a wide area, damaging and exposing threats."),
}
TOWER_ORDER = ["firewall", "filter", "shield", "monitor", "scanner"]
SHIELD_PER_GEN, SHIELD_REGEN = 40.0, 6.0
START_ENERGY = (200, 160, 130)
START_INTEGRITY = (150, 120, 100)
SPEED_MULT = (0.85, 1.0, 1.2)
INTERVAL_MULT = (1.2, 1.0, 0.85)
ENERGY_REGEN = 3.0

# Paths in tile coordinates (col, row). The last waypoint of each path is a server node.
MAPS = {
    1: [[(0, 1), (4, 1), (4, 5), (11, 5)]],
    2: [[(0, 6), (3, 6), (3, 2), (8, 2), (8, 4), (11, 4)]],
    3: [[(0, 1), (7, 1), (7, 6)], [(0, 6), (3, 6), (3, 3), (11, 3)], [(11, 7), (9, 7), (9, 5), (5, 5)]],
    4: [[(0, 0), (5, 0), (5, 3), (10, 3), (10, 7)], [(0, 7), (2, 7), (2, 4), (7, 4), (7, 6), (11, 6)]],
    5: [[(0, 1), (6, 1), (6, 4)], [(0, 6), (4, 6), (4, 4), (6, 4)], [(11, 1), (8, 1), (8, 4), (6, 4)]],
}


def tile_to_world(c, r):
    return ((c - (COLS - 1) / 2) * TILE, (r - (ROWS - 1) / 2) * TILE)


def path_tiles(points):
    """All tiles covered by an axis-aligned polyline."""
    tiles = set()
    for (c0, r0), (c1, r1) in zip(points, points[1:]):
        for c in range(min(c0, c1), max(c0, c1) + 1):
            for r in range(min(r0, r1), max(r0, r1) + 1):
                tiles.add((c, r))
    return tiles


class Node:
    def __init__(self, index, tile):
        self.index, self.tile = index, tile
        self.pos = tile_to_world(*tile)
        self.shield = 0.0
        self.shield_max = 0.0
        self.hits = 0            # damage events that got through the shield


class Tower:
    def __init__(self, kind, tile):
        self.kind, self.cfg, self.tile = kind, TOWERS[kind], tile
        self.pos = tile_to_world(*tile)
        self.cd_t = 0.0
        self.pulse_t = self.cfg.get("pulse_cd", 0.0)
        self.buff = 1.0


def make_waves(level, difficulty, seed=None):
    """Deterministic wave list: each wave is [(spawn_time, kind, path_index), ...]."""
    rng = random.Random(seed if seed is not None else level * 101 + difficulty)
    n_waves = (3, 4, 4, 5, 6)[level - 1]
    pool = UNLOCKED[level]
    n_paths = len(MAPS[level])
    interval = 1.1 * INTERVAL_MULT[difficulty]
    waves = []
    for w in range(n_waves):
        count = 5 + level + 2 * w
        kinds = [pool[min(len(pool) - 1, rng.randint(0, min(len(pool) - 1, 1 + w)))] for _ in range(count)]
        if w == n_waves - 1:
            for i, k in enumerate(pool):          # the last wave shows every unlocked type
                kinds[i] = k
            rng.shuffle(kinds)
        waves.append([(round(i * interval, 2), kinds[i], i % n_paths) for i in range(count)])
    return waves


class DefenseSystem:
    def __init__(self, level, difficulty=1):
        self.level, self.difficulty = level, difficulty
        self.paths = [Path([tile_to_world(*p) for p in pts], i) for i, pts in enumerate(MAPS[level])]
        self.nodes = [Node(i, pts[-1]) for i, pts in enumerate(MAPS[level])]
        self.blocked_tiles = set()
        for pts in MAPS[level]:
            self.blocked_tiles |= path_tiles(pts)
        self.towers = []
        self.energy = float(START_ENERGY[difficulty])
        self.integrity = float(START_INTEGRITY[difficulty])
        self.max_integrity = self.integrity
        self.threats = []
        self.blocked_count = 0
        self.speed_mult = SPEED_MULT[difficulty]

    # ---- building ------------------------------------------------------
    def can_place(self, tile):
        c, r = tile
        return (0 <= c < COLS and 0 <= r < ROWS and tile not in self.blocked_tiles
                and all(t.tile != tile for t in self.towers))

    def place(self, kind, tile):
        """Returns (ok, message)."""
        cfg = TOWERS[kind]
        if not self.can_place(tile):
            return False, "You cannot build there. Use a dark tile that is not on the data path."
        if self.energy < cfg["cost"]:
            return False, f"Not enough energy for a {cfg['name']} ({cfg['cost']} needed)."
        self.energy -= cfg["cost"]
        self.towers.append(Tower(kind, tile))
        return True, f"{cfg['name']} online."

    def spawn(self, kind, path_index):
        t = Threat(kind, self.paths[path_index], self.speed_mult)
        self.threats.append(t)
        return t

    # ---- simulation ----------------------------------------------------
    def update(self, dt):
        """Advance one frame. Returns events: ('shot', tower, threat), ('kill', threat),
        ('pulse', tower), ('leak', threat, node, damage, absorbed)."""
        ev = []
        self.energy += ENERGY_REGEN * dt
        towers = self.towers
        for t in towers:
            t.buff = 1.0
        for m in (t for t in towers if t.cfg.get("buff")):
            for o in towers:
                if o is not m and math.dist(o.pos, m.pos) <= m.cfg["range"]:
                    o.buff = max(o.buff, m.cfg["buff"])
        live = [th for th in self.threats if th.alive]
        for t in towers:
            if t.cfg.get("reveals") or t.cfg.get("slow"):
                for th in live:
                    if math.dist(th.pos, t.pos) <= t.cfg["range"]:
                        if t.cfg.get("reveals"):
                            th.reveal_t = max(th.reveal_t, 0.4)
                        if t.cfg.get("slow"):
                            th.slow = min(th.slow, t.cfg["slow"])
        # node shields
        for n in self.nodes:
            gens = sum(1 for t in towers if t.kind == "shield" and math.dist(t.pos, n.pos) <= t.cfg["range"])
            n.shield_max = SHIELD_PER_GEN * gens
            n.shield = min(n.shield_max, n.shield + SHIELD_REGEN * gens * dt)
        # attacks
        for t in towers:
            t.cd_t = max(0.0, t.cd_t - dt)
            cfg = t.cfg
            if cfg.get("pulse_dmg"):
                t.pulse_t -= dt
                if t.pulse_t <= 0:
                    t.pulse_t = cfg["pulse_cd"]
                    ev.append(("pulse", t))
                    for th in live:
                        if th.alive and math.dist(th.pos, t.pos) <= cfg["range"]:
                            th.reveal_t = max(th.reveal_t, 0.8)
                            if th.damage(cfg["pulse_dmg"] * t.buff):
                                ev.append(("kill", th))
            if cfg.get("dmg") and t.cd_t <= 0:
                cands = [th for th in live if th.alive and th.visible and math.dist(th.pos, t.pos) <= cfg["range"]]
                if cands:
                    target = max(cands, key=lambda th: th.progress)
                    t.cd_t = cfg["cd"]
                    ev.append(("shot", t, target))
                    if target.damage(cfg["dmg"] * t.buff):
                        ev.append(("kill", target))
        # movement / leaks
        for th in live:
            if not th.alive:
                continue
            th.step(dt)
            if th.leaked:
                node = self.nodes[th.path.node_index]
                absorbed = min(node.shield, th.cfg["leak"])
                node.shield -= absorbed
                through = th.cfg["leak"] - absorbed
                if through > 0:
                    node.hits += 1
                    self.integrity -= through
                ev.append(("leak", th, node, through, absorbed))
        for e in ev:
            if e[0] == "kill" and not e[1].scored:
                e[1].scored = True
                self.blocked_count += 1
                self.energy += KILL_ENERGY
        self.threats = [th for th in self.threats if th.alive]
        return ev

    @property
    def failed(self):
        return self.integrity <= 0

    @property
    def protected_nodes(self):
        return sum(1 for n in self.nodes if n.hits == 0)

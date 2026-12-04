"""CODE RUNNER: pure platformer physics and rules (no Ursina), so everything can be unit-tested.

World units: 1.0 = one tile. x grows to the right, y grows upwards. A player's position is
(px, py) = (horizontal centre, feet). Platforms are described by their left edge and TOP surface.

Features: gravity, jumping (with coyote time and jump buffering), landing on platforms (solid blocks,
one-way floating platforms, moving platforms that carry the player, falling platforms), head bumps,
side walls, static / patrolling / timed / bobbing hazards, stomping bugs, five kinds of collectibles,
checkpoints, lives with respawn, falling into a gap, and the finish gate.
"""
import math

GRAVITY = -38.0
MAX_FALL = -26.0
SUBSTEP = 1.0 / 120.0
PLAYER_W = 0.6
PLAYER_H = 1.0
HURT_INSET = 0.08          # hazards use a slightly smaller player box (forgiving)
KILL_Y = -9.0              # falling below this loses a life
INVULN_TIME = 1.6
JUMP_BUFFER = 0.12
STOMP_BOUNCE = 10.5
STOMP_POINTS = 100
STOMP_MIN_FALL = 1.0       # must be moving down at least this fast to stomp
LEFT_LIMIT = 0.3

# index = difficulty (0 Beginner, 1 Intermediate, 2 Expert)
PARAMS = (
    dict(speed=6.8, jump_v=16.2, lives=5, gap_scale=0.85, coyote=0.14, fall_delay=0.80,
         hazard_speed=0.75, platform_speed=0.80, flame_on=0.40),
    dict(speed=6.5, jump_v=15.5, lives=4, gap_scale=1.00, coyote=0.10, fall_delay=0.55,
         hazard_speed=1.00, platform_speed=1.00, flame_on=0.50),
    dict(speed=6.5, jump_v=15.0, lives=3, gap_scale=1.12, coyote=0.08, fall_delay=0.40,
         hazard_speed=1.30, platform_speed=1.25, flame_on=0.60),
)

ITEM_KINDS = {
    # kind: (points, display name)
    "coin": (10, "Computer Coin"),
    "usb": (25, "USB Drive"),
    "ram": (40, "RAM Module"),
    "cpu": (60, "Processor Chip"),
    "crystal": (100, "Data Crystal"),
}
ITEM_ORDER = ("coin", "usb", "ram", "cpu", "crystal")


def params_for(difficulty):
    return PARAMS[max(0, min(2, difficulty))]


def jump_apex(p):
    return p["jump_v"] ** 2 / (2 * -GRAVITY)


def jump_reach(p, dy):
    """Horizontal distance a jump can cover to land on a surface `dy` above (or below) the takeoff."""
    disc = p["jump_v"] ** 2 + 2 * GRAVITY * dy
    if disc < 0:
        return 0.0
    t = (p["jump_v"] + math.sqrt(disc)) / -GRAVITY      # time of the descending crossing of dy
    return p["speed"] * t


class _Clone:
    """Cheap shallow copy of a plain object (used by the test bot for look-ahead)."""
    def clone(self):
        n = object.__new__(type(self))
        n.__dict__.update(self.__dict__)
        return n


class Platform(_Clone):
    """kind: 'solid' (ground / blocks: blocks from every side), 'oneway' (floating: land from above),
    'moving' (one-way, oscillates and carries the player), 'falling' (one-way, drops after a delay)."""

    def __init__(self, left, top, w, h=0.6, kind="solid", ax=0.0, ay=0.0, period=4.0, phase=0.0,
                 fall_delay=0.55):
        self.base_left, self.base_top = left, top
        self.left, self.top, self.w, self.h = left, top, w, h
        self.kind = kind
        self.ax, self.ay, self.period, self.phase = ax, ay, period, phase
        self.fall_delay = fall_delay
        self.dx = self.dy = 0.0
        self.state = "idle"      # falling platforms: idle | shaking | falling | gone
        self.timer = 0.0
        self.vy = 0.0
        self.shake = 0.0

    @property
    def right(self):
        return self.left + self.w

    @property
    def bottom(self):
        return self.top - self.h

    @property
    def solid(self):
        return self.kind == "solid"

    @property
    def present(self):
        return self.state != "gone"

    @property
    def dynamic(self):
        return self.kind in ("moving", "falling")

    def reset(self):
        self.left, self.top = self.base_left, self.base_top
        self.state = "idle"
        self.timer = self.vy = self.dx = self.dy = self.shake = 0.0

    def trigger(self):
        if self.kind == "falling" and self.state == "idle":
            self.state = "shaking"
            self.timer = self.fall_delay

    def update(self, dt, t):
        ol, ot = self.left, self.top
        if self.kind == "moving":
            ang = 2 * math.pi * (t / self.period) + self.phase
            self.left = self.base_left + self.ax * math.sin(ang)
            self.top = self.base_top + self.ay * math.sin(ang)
        elif self.kind == "falling":
            if self.state == "shaking":
                self.timer -= dt
                self.shake = math.sin(t * 60.0) * 0.04
                if self.timer <= 0:
                    self.state = "falling"
                    self.vy = 0.0
                    self.shake = 0.0
            elif self.state == "falling":
                self.vy = max(MAX_FALL, self.vy + GRAVITY * 0.6 * dt)
                self.top += self.vy * dt
                if self.top < KILL_Y - 4:
                    self.state = "gone"
        self.dx, self.dy = self.left - ol, self.top - ot


class Hazard(_Clone):
    """kind: 'spike' (static), 'bug' (patrols, can be stomped), 'flame' (timed on/off),
    'orb' (bobs up and down)."""

    def __init__(self, kind, x, y, w=0.8, h=0.8, x0=None, x1=None, speed=0.0, period=3.0,
                 on_frac=0.5, phase=0.0, amp=0.0):
        self.kind = kind
        self.x, self.y, self.w, self.h = x, y, w, h        # centre x, centre y
        self.base_x, self.base_y = x, y
        self.x0 = x if x0 is None else x0
        self.x1 = x if x1 is None else x1
        self.speed = speed
        self.dir = 1
        self.period, self.on_frac, self.phase, self.amp = period, on_frac, phase, amp
        self.alive = True
        self.active = True

    @property
    def stompable(self):
        return self.kind == "bug"

    @property
    def harmful(self):
        return self.alive and self.active

    def rect(self):
        return (self.x - self.w / 2, self.y - self.h / 2, self.x + self.w / 2, self.y + self.h / 2)

    def reset(self):
        self.x, self.y, self.alive, self.active, self.dir = self.base_x, self.base_y, True, True, 1

    def update(self, dt, t):
        if self.kind == "bug" and self.alive:
            self.x += self.dir * self.speed * dt
            if self.x >= self.x1:
                self.x, self.dir = self.x1, -1
            elif self.x <= self.x0:
                self.x, self.dir = self.x0, 1
        elif self.kind == "orb":
            self.y = self.base_y + self.amp * math.sin(2 * math.pi * (t / self.period) + self.phase)
        elif self.kind == "flame":
            self.active = ((t / self.period + self.phase) % 1.0) < self.on_frac


class Item(_Clone):
    def __init__(self, kind, x, y):
        self.kind, self.x, self.y = kind, x, y
        self.taken = False

    @property
    def points(self):
        return ITEM_KINDS[self.kind][0]


class LevelData:
    """Everything that defines one level at one difficulty (built by levels.build_level)."""

    def __init__(self, number, theme):
        self.number = number
        self.theme = theme
        self.platforms = []
        self.hazards = []
        self.items = []
        self.checkpoints = []        # (x, y_feet) in increasing x
        self.start = (2.0, 0.0)
        self.finish_x = 100.0
        self.finish_y = 0.0
        self.length = 110.0
        self.links = []              # jump links recorded by the builder: dicts(gap, dy, kind)


def _overlap(a_l, a_b, a_r, a_t, b_l, b_b, b_r, b_t):
    return a_l < b_r and a_r > b_l and a_b < b_t and a_t > b_b


class RunnerWorld:
    def __init__(self, level, difficulty):
        self.level = level
        self.difficulty = max(0, min(2, difficulty))
        self.p = params_for(self.difficulty)
        self.platforms = [pl.clone() for pl in level.platforms]
        self.hazards = [h.clone() for h in level.hazards]
        self.items = [i.clone() for i in level.items]
        self.dynamic = [pl for pl in self.platforms if pl.dynamic]
        self.moving_hazards = [h for h in self.hazards if h.kind in ("bug", "orb", "flame")]
        self.t = 0.0
        self.lives = self.p["lives"]
        self.max_lives = self.p["lives"]
        self.checkpoint = -1
        self.points = 0
        self.collected = {k: 0 for k in ITEM_ORDER}
        self.deaths = 0
        self.stomps = 0
        self.finished = False
        self.game_over = False
        self.px, self.py = level.start
        self.vx = self.vy = 0.0
        self.facing = 1
        self.on_ground = False
        self.ground = None
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.invuln = 0.0
        self.moving = 0

    # ------------------------------------------------------------------ helpers
    def clone(self):
        n = object.__new__(RunnerWorld)
        n.__dict__.update(self.__dict__)
        n.platforms = [pl.clone() for pl in self.platforms]
        n.hazards = [h.clone() for h in self.hazards]
        n.items = [i.clone() for i in self.items]
        n.dynamic = [pl for pl in n.platforms if pl.dynamic]
        n.moving_hazards = [h for h in n.hazards if h.kind in ("bug", "orb", "flame")]
        n.collected = dict(self.collected)
        n.ground = None
        if self.ground is not None:
            n.ground = n.platforms[self.platforms.index(self.ground)]
        return n

    @property
    def items_collected(self):
        return sum(self.collected.values())

    @property
    def items_total(self):
        return len(self.items)

    @property
    def progress(self):
        return max(0.0, min(1.0, (self.px - self.level.start[0]) / max(1.0, self.level.finish_x - self.level.start[0])))

    def _player_rect(self, inset=0.0):
        return (self.px - PLAYER_W / 2 + inset, self.py + inset, self.px + PLAYER_W / 2 - inset,
                self.py + PLAYER_H - inset)

    # -------------------------------------------------------------------- update
    def update(self, dt, move=0, jump_pressed=False):
        """Advance the world by dt seconds. move: -1, 0 or 1. Returns a list of event tuples:
        ("jump",) ("land",) ("collect", item) ("stomp", hazard) ("checkpoint", index)
        ("hurt", reason) ("lost_life", reason) ("game_over",) ("finish",)."""
        events = []
        if self.finished or self.game_over:
            return events
        self.moving = move
        if move:
            self.facing = 1 if move > 0 else -1
        if jump_pressed:
            self.jump_buffer = JUMP_BUFFER
        remaining = min(dt, 0.1)
        while remaining > 1e-9 and not (self.finished or self.game_over):
            h = min(SUBSTEP, remaining)
            remaining -= h
            self._step(h, move, events)
        return events

    def _step(self, h, move, events):
        self.t += h
        for pl in self.dynamic:
            pl.update(h, self.t)
        for hz in self.moving_hazards:
            hz.update(h, self.t)
        if self.invuln > 0:
            self.invuln = max(0.0, self.invuln - h)
        if self.jump_buffer > 0:
            self.jump_buffer -= h

        # carried by the platform we stand on
        if self.ground is not None and self.ground.present and (self.ground.dx or self.ground.dy):
            self.px += self.ground.dx
            self.py += self.ground.dy

        # jump
        if self.jump_buffer > 0 and (self.on_ground or self.coyote > 0):
            self.vy = self.p["jump_v"]
            self.on_ground = False
            self.ground = None
            self.coyote = 0.0
            self.jump_buffer = 0.0
            events.append(("jump",))

        # horizontal movement + side collisions with solid blocks
        self.vx = move * self.p["speed"]
        nx = self.px + self.vx * h
        nx = max(LEFT_LIMIT, min(self.level.length - 0.3, nx))
        for pl in self.platforms:
            if not pl.solid or not pl.present or pl.right < nx - 1 or pl.left > nx + 1:
                continue
            if self.py < pl.top - 0.05 and self.py + PLAYER_H > pl.bottom + 0.05 and \
                    nx - PLAYER_W / 2 < pl.right and nx + PLAYER_W / 2 > pl.left:
                if self.vx > 0 or (self.vx == 0 and self.px < (pl.left + pl.right) / 2):
                    nx = pl.left - PLAYER_W / 2
                else:
                    nx = pl.right + PLAYER_W / 2
        self.px = nx

        # vertical movement, landing and head bumps
        was_ground = self.on_ground
        self.vy = max(MAX_FALL, self.vy + GRAVITY * h)
        ny = self.py + self.vy * h
        landed = None
        left, right = self.px - PLAYER_W / 2, self.px + PLAYER_W / 2
        if self.vy <= 0:
            best = None
            for pl in self.platforms:
                if not pl.present or pl.right < left - 0.01 or pl.left > right + 0.01:
                    continue
                if right <= pl.left + 0.02 or left >= pl.right - 0.02:
                    continue
                if self.py >= pl.top - 0.12 and ny <= pl.top + 1e-6:
                    if best is None or pl.top > best.top:
                        best = pl
            if best is not None:
                landed = best
                ny = best.top
                self.vy = 0.0
        else:
            for pl in self.platforms:
                if not pl.solid or not pl.present or pl.right <= left or pl.left >= right:
                    continue
                if self.py + PLAYER_H <= pl.bottom + 0.05 and ny + PLAYER_H >= pl.bottom:
                    ny = pl.bottom - PLAYER_H
                    self.vy = 0.0
        self.py = ny
        if landed is not None:
            self.on_ground = True
            self.ground = landed
            self.coyote = self.p["coyote"]
            landed.trigger()
            if not was_ground:
                events.append(("land",))
        else:
            self.on_ground = False
            self.ground = None
            self.coyote = max(0.0, self.coyote - h)

        self._check_items(events)
        self._check_checkpoints(events)
        self._check_hazards(events)
        if self.py < KILL_Y and not (self.finished or self.game_over):
            self._lose_life("fell", events)
        if not self.finished and not self.game_over and self.px >= self.level.finish_x:
            self.finished = True
            events.append(("finish",))

    # ---------------------------------------------------------------- interactions
    def _check_items(self, events):
        cx, cy = self.px, self.py + PLAYER_H / 2
        for it in self.items:
            if not it.taken and abs(it.x - cx) < 0.6 and abs(it.y - cy) < 0.75:
                it.taken = True
                self.collected[it.kind] += 1
                self.points += it.points
                events.append(("collect", it))

    def _check_checkpoints(self, events):
        cps = self.level.checkpoints
        while self.checkpoint + 1 < len(cps) and self.px >= cps[self.checkpoint + 1][0]:
            self.checkpoint += 1
            events.append(("checkpoint", self.checkpoint))

    def _check_hazards(self, events):
        if self.invuln > 0:
            return
        pl, pb, pr, pt = self._player_rect(HURT_INSET)
        for hz in self.hazards:
            if not hz.harmful:
                continue
            hl, hb, hr, ht = hz.rect()
            if not _overlap(pl, pb, pr, pt, hl, hb, hr, ht):
                continue
            if hz.stompable and self.vy < -STOMP_MIN_FALL and self.py > hz.y - 0.05:
                hz.alive = False
                self.vy = STOMP_BOUNCE
                self.on_ground = False
                self.ground = None
                self.stomps += 1
                self.points += STOMP_POINTS
                events.append(("stomp", hz))
                continue
            self._lose_life(hz.kind, events)
            return

    def _lose_life(self, reason, events):
        self.lives -= 1
        self.deaths += 1
        events.append(("hurt", reason))
        events.append(("lost_life", reason))
        if self.lives <= 0:
            self.lives = 0
            self.game_over = True
            events.append(("game_over",))
            return
        self.respawn()

    def respawn(self):
        """Back to the last checkpoint (or the start) with a short invulnerability."""
        if self.checkpoint >= 0:
            self.px, self.py = self.level.checkpoints[self.checkpoint]
        else:
            self.px, self.py = self.level.start
        self.vx = self.vy = 0.0
        self.on_ground = False
        self.ground = None
        self.coyote = 0.0
        self.jump_buffer = 0.0
        self.invuln = INVULN_TIME
        for pl in self.dynamic:
            if pl.kind == "falling":
                pl.reset()

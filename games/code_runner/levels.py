"""CODE RUNNER: the five level layouts (data built by code) and a reachability validator.

build_level(number, difficulty) returns a physics.LevelData. Layouts are written once and scaled by the
difficulty (gap width, hazard speed, platform speed, falling delay, flame duty) and Expert / Intermediate
add extra obstacles. Every static jump is recorded as a "link" so validate_level() can prove that it is
reachable with the player's real jump speed and height.
"""
from games.code_runner.physics import (Hazard, Item, LevelData, Platform, jump_apex, jump_reach,
                                       params_for)

THEMES = {
    1: dict(name="IT Campus", sky="#4aa3ff", far="#8ec5ff", mid="#3f7fd6", top="#3ddc84", body="#8b5a2b",
            accent="#fbbf24", deco="campus"),
    2: dict(name="Hardware Factory", sky="#2b2f4a", far="#3d4466", mid="#555d86", top="#f59e0b",
            body="#4b5563", accent="#22d3ee", deco="factory"),
    3: dict(name="Software City", sky="#1b1245", far="#2a1b66", mid="#3b2a8f", top="#a855f7",
            body="#312e81", accent="#22d3ee", deco="city"),
    4: dict(name="Cybersecurity Zone", sky="#12061c", far="#2a0f3a", mid="#4a1342", top="#ff4d5e",
            body="#3b0a2a", accent="#22d3ee", deco="cyber"),
    5: dict(name="Digital World", sky="#050b1f", far="#0a1a45", mid="#12306b", top="#22d3ee",
            body="#0f1f45", accent="#a855f7", deco="grid"),
}

BUG_SPEED = 1.6
SPIKE_W, SPIKE_H = 0.7, 0.6


class Builder:
    """Sequential level author: surfaces are added left to right, separated by gaps."""

    def __init__(self, number, difficulty):
        self.d = max(0, min(2, difficulty))
        self.p = params_for(self.d)
        self.lv = LevelData(number, THEMES[number])
        self.x = 0.0            # right-most extent of the last surface
        self.top = 0.0          # top of the last surface
        self.left = 0.0         # left edge of the last ground
        self.length_g = 0.0
        self.first = True

    # --------------------------------------------------------------- surfaces
    def _link(self, gap, dy, kind):
        if not self.first:
            self.lv.links.append(dict(gap=gap, dy=dy, kind=kind))
        self.first = False

    def ground(self, length, gap=0.0, y=None):
        g = gap * self.p["gap_scale"]
        y = self.top if y is None else y
        left = self.x + g
        self._link(g, y - self.top, "ground")
        self.lv.platforms.append(Platform(left, y, length, h=7.0, kind="solid"))
        self.x, self.top, self.left, self.length_g = left + length, y, left, length
        return left

    def hop(self, gap, y, w=3.0):
        g = gap * self.p["gap_scale"]
        left = self.x + g
        self._link(g, y - self.top, "hop")
        self.lv.platforms.append(Platform(left, y, w, h=0.5, kind="oneway"))
        self.x, self.top = left + w, y
        return left

    def faller(self, gap, y, w=2.6):
        g = gap * self.p["gap_scale"]
        left = self.x + g
        self._link(g, y - self.top, "faller")
        self.lv.platforms.append(Platform(left, y, w, h=0.5, kind="falling", fall_delay=self.p["fall_delay"]))
        self.x, self.top = left + w, y
        return left

    def mover(self, gap, y, w=3.0, ax=0.0, ay=0.0, period=5.0, phase=0.0):
        """Moving platform. The platform oscillates +-ax / +-ay around its base position."""
        g = gap * self.p["gap_scale"]
        period = period / self.p["platform_speed"]
        base_left = self.x + g + ax
        self._link(g, y - self.top, "mover")
        self.lv.platforms.append(Platform(base_left, y, w, h=0.5, kind="moving", ax=ax, ay=ay,
                                          period=period, phase=phase))
        self.x, self.top = base_left + ax + w, y
        return base_left

    def floating(self, left, top, w):
        """A decorative / bonus one-way platform that is not part of the main route."""
        self.lv.platforms.append(Platform(left, top, w, h=0.5, kind="oneway"))

    def block(self, left, w, h, base_y=None):
        """Solid block standing on the ground (a wall to jump over)."""
        base = self.top if base_y is None else base_y
        self.lv.platforms.append(Platform(left, base + h, w, h=h, kind="solid"))

    # ------------------------------------------------------------------ extras
    def spike(self, x, y_top, n=1):
        w = SPIKE_W * n + 0.15 * (n - 1)
        self.lv.hazards.append(Hazard("spike", x + w / 2, y_top + SPIKE_H / 2, w=w, h=SPIKE_H))

    def bug(self, x0, x1, y_top, speed=BUG_SPEED):
        self.lv.hazards.append(Hazard("bug", x0, y_top + 0.4, w=0.8, h=0.8, x0=x0, x1=x1,
                                      speed=speed * self.p["hazard_speed"]))

    def flame(self, x, y_top, period=3.0, phase=0.0):
        self.lv.hazards.append(Hazard("flame", x, y_top + 1.1, w=0.9, h=2.2, period=period,
                                      on_frac=self.p["flame_on"], phase=phase))

    def orb(self, x, y_center, amp=1.2, period=3.2, phase=0.0):
        self.lv.hazards.append(Hazard("orb", x, y_center, w=0.8, h=0.8, amp=amp,
                                      period=period / self.p["hazard_speed"], phase=phase))

    def item(self, kind, x, y):
        self.lv.items.append(Item(kind, x, y))

    def row(self, kind, x, y, n, dx=1.0):
        for i in range(n):
            self.item(kind, x + i * dx, y)

    def arc(self, kind, x0, x1, y_base, rise, n):
        for i in range(n):
            t = i / max(1, n - 1)
            self.item(kind, x0 + (x1 - x0) * t, y_base + rise * 4 * t * (1 - t))

    def checkpoint(self, x, y):
        self.lv.checkpoints.append((x, y))

    def finish(self, x):
        self.lv.finish_x = x
        self.lv.finish_y = self.top

    def done(self):
        self.lv.length = self.x + 3.0
        return self.lv


# ======================================================================== levels
def _level1(b):
    """IT Campus: run, jump, a gap, a spike, a step, a bug, a hop chain."""
    g = b.ground(16)
    b.row("coin", g + 5, 1.0, 6)
    g2 = b.ground(10, gap=2.0)
    b.arc("coin", g + 14.5, g2 + 1.5, 1.0, 1.8, 5)
    b.spike(g2 + 5, 0.0)
    b.item("usb", g2 + 5.35, 2.2)
    g3 = b.ground(9, gap=2.2, y=1.0)
    b.floating(g3 + 2.5, 3.2, 4.0)
    b.item("crystal", g3 + 4.5, 4.1)
    b.row("coin", g3 + 1, 2.0, 3)
    g4 = b.ground(12, gap=2.4, y=0.0)
    b.checkpoint(g4 + 1.5, 0.0)
    b.bug(g4 + 4, g4 + 10, 0.0)
    b.row("coin", g4 + 3, 1.0, 7)
    g5 = b.ground(8, gap=2.6)
    b.item("ram", g5 + 4, 1.6)
    h1 = b.hop(2.2, 0.8)
    h2 = b.hop(2.4, 1.6)
    h3 = b.hop(2.4, 0.8)
    b.item("coin", h1 + 1.5, 1.8)
    b.item("usb", h2 + 1.5, 2.6)
    b.item("coin", h3 + 1.5, 1.8)
    g6 = b.ground(12, gap=2.2, y=0.0)
    b.spike(g6 + 4, 0.0, 2)
    b.item("cpu", g6 + 5.2, 2.4)
    b.row("coin", g6 + 8, 1.0, 3)
    if b.d >= 1:
        b.spike(g6 + 9.5, 0.0)
    if b.d >= 2:                                   # Expert: one more hop before the finish
        hx = b.hop(2.4, 1.0, w=2.6)
        b.item("usb", hx + 1.3, 2.0)
    g7 = b.ground(14, gap=2.4, y=0.0)
    b.row("coin", g7 + 2, 1.0, 4)
    b.finish(g7 + 9)


def _level2(b):
    """Hardware Factory: moving platforms, a lift, falling plates, spike corridors."""
    g = b.ground(12)
    b.row("coin", g + 4, 1.0, 5)
    m1 = b.mover(1.5, 0.0, w=3.0, ax=2.0, period=5.0)
    b.arc("coin", m1 - 1, m1 + 3, 1.2, 1.2, 4)
    g2 = b.ground(10, gap=1.5)
    b.spike(g2 + 5, 0.0)
    b.item("ram", g2 + 5.35, 2.4)
    b.checkpoint(g2 + 1.5, 0.0)
    lift = b.mover(2.0, 1.5, w=3.0, ay=1.5, period=4.0)
    g3 = b.ground(11, gap=1.5, y=3.0)
    b.item("usb", lift + 1.5, 3.4)
    b.bug(g3 + 3, g3 + 9, 3.0)
    b.row("coin", g3 + 2, 4.0, 6)
    f1 = b.faller(2.2, 2.0)
    f2 = b.faller(1.8, 1.2)
    f3 = b.faller(1.8, 2.0)
    b.item("coin", f1 + 1.3, 3.0)
    b.item("coin", f2 + 1.3, 2.2)
    b.item("cpu", f3 + 1.3, 3.0)
    g4 = b.ground(15, gap=1.8, y=0.0)
    b.checkpoint(g4 + 1.5, 0.0)
    b.spike(g4 + 4, 0.0, 2)
    b.spike(g4 + 10, 0.0, 3)
    b.arc("coin", g4 + 3.5, g4 + 7.5, 1.0, 2.0, 5)
    b.item("ram", g4 + 11.2, 3.0)
    m2 = b.mover(2.0, 0.0, w=3.0, ax=2.2, period=4.5, phase=1.5)
    m3 = b.mover(2.2, 1.0, w=3.0, ax=1.8, period=4.0)
    b.item("crystal", m3 + 1.5, 2.6)
    if b.d >= 1:
        b.item("coin", m2 + 1.5, 1.4)
    if b.d >= 2:                                   # Expert: an extra falling plate
        fx = b.faller(2.0, 0.8, w=2.4)
        b.item("coin", fx + 1.2, 2.0)
    g5 = b.ground(15, gap=2.0, y=0.0)
    if b.d >= 2:
        b.bug(g5 + 3, g5 + 9, 0.0)
    b.row("coin", g5 + 2, 1.0, 5)
    b.finish(g5 + 10)


def _level3(b):
    """Software City: skyscraper steps, upper routes, bugs, a vertical elevator."""
    g = b.ground(12)
    b.row("coin", g + 3, 1.0, 5)
    g2 = b.ground(8, gap=2.0, y=1.5)
    b.bug(g2 + 1, g2 + 6, 1.5)
    g3 = b.ground(8, gap=2.2, y=3.0)
    b.checkpoint(g3 + 1.5, 3.0)
    b.row("coin", g3 + 2, 4.0, 4)
    b.item("ram", g3 + 5, 5.4)
    h1 = b.hop(2.2, 4.4, w=3.0)
    h2 = b.hop(2.4, 5.4, w=3.0)
    b.item("usb", h2 + 1.5, 6.4)
    g4 = b.ground(10, gap=2.4, y=3.5)
    b.bug(g4 + 2, g4 + 8, 3.5)
    b.item("cpu", g4 + 5, 5.0)
    elev = b.mover(2.0, 2.0, w=3.0, ay=1.5, period=4.5)
    g5 = b.ground(9, gap=1.5, y=0.5)
    b.floating(g5 + 2.5, 2.7, 4.0)
    b.item("crystal", g5 + 4.5, 3.6)
    b.spike(g5 + 6, 0.5, 2)
    b.row("coin", g5 + 1, 1.5, 3)
    g6 = b.ground(14, gap=2.6, y=0.0)
    b.checkpoint(g6 + 1.5, 0.0)
    b.bug(g6 + 3, g6 + 7, 0.0)
    b.bug(g6 + 8, g6 + 12.5, 0.0)
    b.row("coin", g6 + 2, 1.0, 8)
    s1 = b.hop(2.4, 1.2, w=2.6)
    s2 = b.hop(2.6, 2.4, w=2.6)
    s3 = b.hop(2.6, 1.2, w=2.6)
    b.item("ram", s2 + 1.3, 3.4)
    if b.d >= 2:                                   # Expert: a taller fourth step
        s4 = b.hop(2.6, 2.4, w=2.6)
        b.item("coin", s4 + 1.3, 3.4)
    g7 = b.ground(15, gap=2.4, y=0.0)
    b.row("coin", g7 + 2, 1.0, 5)
    b.spike(g7 + 8, 0.0, 2)
    b.finish(g7 + 10.5)


def _level4(b):
    """Cybersecurity Zone: firewall flames, virus orbs, falling plates, narrow ledges."""
    g = b.ground(12)
    b.row("coin", g + 3, 1.0, 5)
    g2 = b.ground(16, gap=2.2)
    b.flame(g2 + 5, 0.0, phase=0.0)
    b.flame(g2 + 11, 0.0, phase=0.5)
    b.row("coin", g2 + 2, 1.0, 3)
    b.item("usb", g2 + 8, 1.2)
    b.checkpoint(g2 + 1.5, 0.0)
    f1 = b.faller(2.2, 0.0, w=2.4)
    f2 = b.faller(1.8, 0.8, w=2.4)
    f3 = b.faller(1.8, 0.0, w=2.4)
    b.item("coin", f1 + 1.2, 1.2)
    b.item("coin", f2 + 1.2, 2.0)
    b.item("ram", f3 + 1.2, 1.2)
    g3 = b.ground(14, gap=1.8)
    b.orb(g3 + 5, 2.4, amp=1.2, period=3.2)
    b.orb(g3 + 10, 2.4, amp=1.2, period=3.2, phase=3.1)
    b.item("cpu", g3 + 7.5, 1.2)
    b.row("coin", g3 + 2, 1.0, 3)
    h1 = b.hop(2.4, 1.0, w=2.2)
    h2 = b.hop(2.6, 2.0, w=2.2)
    h3 = b.hop(2.6, 1.0, w=2.2)
    b.orb(h2 + 1.1, 4.6, amp=0.8, period=2.8)
    b.item("crystal", h2 + 1.1, 3.0)
    g4 = b.ground(16, gap=2.4, y=0.0)
    b.checkpoint(g4 + 1.5, 0.0)
    b.bug(g4 + 2, g4 + 6, 0.0)
    b.flame(g4 + 8, 0.0, phase=0.25)
    b.spike(g4 + 11, 0.0, 2)
    b.row("coin", g4 + 2, 1.0, 5)
    m1 = b.mover(2.0, 0.0, w=3.0, ax=2.0, period=4.0)
    if b.d >= 1:
        b.orb(m1 + 1.5, 3.4, amp=0.7, period=3.0, phase=1.0)
    if b.d >= 2:                                   # Expert: a narrow stepping stone
        hx = b.hop(2.4, 1.0, w=2.0)
        b.item("coin", hx + 1.0, 2.0)
    g5 = b.ground(16, gap=2.0, y=0.0)
    b.flame(g5 + 5, 0.0, phase=0.0)
    if b.d >= 2:
        b.flame(g5 + 9, 0.0, phase=0.5)
    b.bug(g5 + 10, g5 + 14, 0.0)
    b.row("coin", g5 + 2, 1.0, 3)
    b.finish(g5 + 12)


def _level5(b):
    """Digital World: everything, longest, with the most complex layout."""
    g = b.ground(10)
    b.row("coin", g + 3, 1.0, 4)
    g2 = b.ground(8, gap=2.2, y=1.5)
    b.bug(g2 + 1, g2 + 6, 1.5)
    f1 = b.faller(2.2, 2.5, w=2.4)
    f2 = b.faller(1.8, 3.3, w=2.4)
    f3 = b.faller(1.8, 2.5, w=2.4)
    b.item("coin", f1 + 1.2, 3.7)
    b.item("ram", f2 + 1.2, 4.5)
    b.item("coin", f3 + 1.2, 3.7)
    g3 = b.ground(14, gap=1.8, y=1.0)
    b.checkpoint(g3 + 1.5, 1.0)
    b.flame(g3 + 5, 1.0, phase=0.0)
    b.flame(g3 + 10, 1.0, phase=0.5)
    b.row("coin", g3 + 2, 2.0, 3)
    b.item("usb", g3 + 7.5, 2.4)
    m1 = b.mover(2.0, 1.0, w=3.0, ax=2.2, period=4.5)
    m2 = b.mover(2.0, 2.0, w=3.0, ay=1.5, period=4.0, phase=1.0)
    b.orb(m2 + 1.5, 5.4, amp=0.8, period=3.0)
    b.item("crystal", m2 + 1.5, 3.4)
    g4 = b.ground(12, gap=1.5, y=3.0)
    b.bug(g4 + 2, g4 + 5, 3.0)
    b.bug(g4 + 6, g4 + 10, 3.0)
    b.item("cpu", g4 + 7, 4.8)
    b.checkpoint(g4 + 1.5, 3.0)
    h1 = b.hop(2.4, 2.0, w=2.2)
    h2 = b.hop(2.6, 0.8, w=2.2)
    h3 = b.hop(2.6, 2.0, w=2.2)
    h4 = b.hop(2.6, 0.8, w=2.2)
    b.orb(h2 + 1.1, 3.4, amp=0.8, period=2.8, phase=0.5)
    b.item("ram", h3 + 1.1, 3.0)
    g5 = b.ground(16, gap=2.4, y=0.0)
    b.checkpoint(g5 + 1.5, 0.0)
    b.spike(g5 + 4, 0.0, 3)
    b.flame(g5 + 9, 0.0, phase=0.25)
    b.bug(g5 + 11, g5 + 15, 0.0)
    b.arc("coin", g5 + 3.2, g5 + 7.8, 1.0, 2.6, 6)
    if b.d >= 1:
        b.orb(g5 + 12.5, 3.2, amp=0.6, period=3.0)
    m3 = b.mover(2.0, 0.0, w=3.0, ax=2.2, period=4.0, phase=2.0)
    f4 = b.faller(2.0, 0.8, w=2.4)
    f5 = b.faller(1.8, 1.6, w=2.4)
    f6 = b.faller(1.8, 0.8, w=2.4)
    b.item("usb", f5 + 1.2, 2.8)
    b.item("coin", f4 + 1.2, 2.0)
    b.item("coin", f6 + 1.2, 2.0)
    if b.d >= 2:                                   # Expert: one more moving platform
        m4 = b.mover(2.0, 0.8, w=3.0, ax=1.8, period=4.2, phase=0.7)
        b.item("coin", m4 + 1.5, 2.0)
    g6 = b.ground(14, gap=2.0, y=0.0)
    b.flame(g6 + 5, 0.0, phase=0.0)
    if b.d >= 2:
        b.flame(g6 + 9, 0.0, phase=0.6)
    b.bug(g6 + 7, g6 + 12, 0.0)
    b.row("coin", g6 + 2, 1.0, 3)
    b.finish(g6 + 11)


_BUILDERS = {1: _level1, 2: _level2, 3: _level3, 4: _level4, 5: _level5}


def build_level(number, difficulty):
    b = Builder(number, difficulty)
    _BUILDERS[number](b)
    lv = b.done()
    lv.start = (2.0, 0.0)
    return lv


# ================================================================== validation
def validate_level(lv, difficulty, margin=1.25, rise_margin=0.7):
    """Return a list of problems (empty = all static jumps reachable with a safety margin).

    Checks: every recorded jump link can be crossed (horizontal reach >= gap * margin and the rise is
    below the jump apex minus rise_margin); items are not inside solid ground; the finish gate and
    every checkpoint stand on ground; the start has ground below it."""
    p = params_for(difficulty)
    problems = []
    for i, link in enumerate(lv.links):
        gap, dy, kind = link["gap"], link["dy"], link["kind"]
        if dy > jump_apex(p) - rise_margin:
            problems.append(f"link {i} ({kind}): rise {dy:.2f} too high (apex {jump_apex(p):.2f})")
        if gap > 0 and jump_reach(p, dy) < gap * margin:
            problems.append(f"link {i} ({kind}): gap {gap:.2f} not reachable (reach "
                            f"{jump_reach(p, dy):.2f}, dy {dy:.2f})")
    solids = [pl for pl in lv.platforms if pl.solid]

    def ground_at(x, y):
        return any(pl.left - 0.01 <= x <= pl.right + 0.01 and abs(pl.top - y) < 0.01 for pl in lv.platforms)

    if not ground_at(lv.start[0], lv.start[1]):
        problems.append("start is not on a platform")
    for n, (x, y) in enumerate(lv.checkpoints):
        if not ground_at(x, y):
            problems.append(f"checkpoint {n} is not on a platform")
    if not any(pl.left <= lv.finish_x <= pl.right and pl.solid for pl in solids):
        problems.append("finish gate is not on solid ground")
    for it in lv.items:
        for pl in solids:
            if pl.left < it.x < pl.right and pl.bottom < it.y < pl.top:
                problems.append(f"{it.kind} at ({it.x:.1f},{it.y:.1f}) is inside a solid block")
    return problems


def preview(lv, width=150):
    """ASCII side view for debugging layouts (not used by the game)."""
    cols = int(lv.length) + 2
    rows = 12
    grid = [[" "] * cols for _ in range(rows)]

    def put(x, y, ch):
        cx, cy = int(x), rows - 1 - int(round(y)) - 3
        if 0 <= cx < cols and 0 <= cy < rows:
            grid[cy][cx] = ch
    for pl in lv.platforms:
        ch = {"solid": "#", "oneway": "=", "moving": "~", "falling": "f"}[pl.kind]
        for x in range(int(pl.left), int(pl.right) + 1):
            put(x, pl.top, ch)
    for h in lv.hazards:
        put(h.x, h.y, {"spike": "^", "bug": "b", "flame": "F", "orb": "O"}[h.kind])
    for it in lv.items:
        put(it.x, it.y, "o")
    for x, y in lv.checkpoints:
        put(x, y + 1, "C")
    put(lv.finish_x, lv.finish_y + 1, "G")
    return "\n".join("".join(r) for r in grid)

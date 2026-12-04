"""Bug Hunter campaign rules. Pure Python (no engine): fully unit-testable."""
import random

TERMINAL_NEED = 2          # captures near a terminal to restore it
REACTOR_HOLD = 3.0         # seconds standing on the reactor pad
CARRIERS = ("hopper", "armored", "elite")   # bug types that can drop system fragments

LEVELS = {
    1: dict(arena=22, quota={"basic": 10}, interval=2.2, max_alive=4, terminals=0, fragments=0,
            obstacles=0, reactor=False),
    2: dict(arena=24, quota={"basic": 6, "speed": 6}, interval=1.8, max_alive=5, terminals=3,
            fragments=0, obstacles=6, reactor=False),
    3: dict(arena=26, quota={"speed": 3, "hopper": 4, "armored": 2}, interval=1.7, max_alive=5,
            terminals=0, fragments=3, obstacles=5, reactor=False),
    4: dict(arena=26, quota={"speed": 3, "hopper": 4, "armored": 3, "elite": 1}, interval=1.5,
            max_alive=6, terminals=0, fragments=4, obstacles=7, reactor=False),
    5: dict(arena=28, quota={"basic": 3, "speed": 3, "hopper": 3, "armored": 3, "elite": 3},
            interval=1.3, max_alive=7, terminals=0, fragments=5, obstacles=6, reactor=True),
}

# per-difficulty (Beginner, Intermediate, Expert)
SPEED_MULT = (0.8, 1.0, 1.3)
ALIVE_BONUS = (0, 0, 1)
INTERVAL_MULT = (1.25, 1.0, 0.8)


class MissionTracker:
    def __init__(self, level, difficulty=1):
        self.level = level
        self.cfg = LEVELS[level]
        self.difficulty = difficulty
        self.lives = 3
        self.captured = {t: 0 for t in self.cfg["quota"]}
        self.fragments_dropped = 0
        self.fragments_collected = 0
        self.terminal_progress = [0] * self.cfg["terminals"]
        self.escaped = 0
        self.reactor_time = 0.0
        self.finished = False

    # ---- spawning ----------------------------------------------------------
    @property
    def max_alive(self):
        return self.cfg["max_alive"] + ALIVE_BONUS[self.difficulty]

    @property
    def spawn_interval(self):
        return self.cfg["interval"] * INTERVAL_MULT[self.difficulty]

    def needs(self, alive):
        """Per-type count still to be spawned so the quota stays reachable."""
        return {t: self.cfg["quota"][t] - self.captured[t] - alive.get(t, 0)
                for t in self.cfg["quota"]}

    def choose_spawn(self, alive, rng=random):
        needs = {t: n for t, n in self.needs(alive).items() if n > 0}
        if not needs and self.quota_done and not self.terminals_done and sum(alive.values()) == 0:
            # Quota met but terminals still unpowered: keep supplying bugs so the level can finish.
            needs = {next(iter(self.cfg["quota"])): 1}
        if not needs or sum(alive.values()) >= self.max_alive:
            return None
        types = list(needs)
        return rng.choices(types, weights=[needs[t] for t in types])[0]

    # ---- events ------------------------------------------------------------
    def capture(self, bug_type, terminal_index=None):
        """Register a capture. Returns a list of event names for the game to react to."""
        events = ["capture"]
        if bug_type in self.captured:
            self.captured[bug_type] += 1
        if terminal_index is not None and self.terminal_progress:
            before = self.terminal_progress[terminal_index]
            if before < TERMINAL_NEED:
                self.terminal_progress[terminal_index] = before + 1
                events.append("terminal_progress")
                if before + 1 == TERMINAL_NEED:
                    events.append("terminal_restored")
        if (bug_type in CARRIERS and self.fragments_dropped < self.cfg["fragments"]):
            self.fragments_dropped += 1
            events.append("fragment_drop")
        return events

    def collect_fragment(self):
        self.fragments_collected += 1
        events = ["fragment"]
        total = self.cfg["fragments"]
        if self.level == 3 and self.fragments_collected == 1:
            events.append("null_hint")
        if self.level == 4 and self.fragments_collected == total:
            events.append("null_reveal")
        return events

    def escape(self):
        """A bug escaped. Returns True when no lives remain (game over)."""
        self.escaped += 1
        self.lives = max(0, self.lives - 1)
        return self.lives == 0

    # ---- progress ----------------------------------------------------------
    @property
    def quota_done(self):
        return all(self.captured[t] >= n for t, n in self.cfg["quota"].items())

    @property
    def terminals_done(self):
        return all(p >= TERMINAL_NEED for p in self.terminal_progress)

    @property
    def fragments_done(self):
        return self.fragments_collected >= self.cfg["fragments"]

    @property
    def objectives_done(self):
        return self.quota_done and self.terminals_done and self.fragments_done

    @property
    def reactor_phase(self):
        return self.cfg["reactor"] and self.objectives_done

    def update_reactor(self, on_pad, dt):
        if not self.reactor_phase:
            return False
        self.reactor_time = self.reactor_time + dt if on_pad else max(0.0, self.reactor_time - dt)
        return self.reactor_time >= REACTOR_HOLD

    def level_complete(self):
        if not self.objectives_done:
            return False
        return (not self.cfg["reactor"]) or self.reactor_time >= REACTOR_HOLD

    def objective_lines(self):
        lines = []
        for t, n in self.cfg["quota"].items():
            lines.append(f"{t.title()} bugs {min(self.captured[t], n)}/{n}")
        if self.cfg["terminals"]:
            done = sum(1 for p in self.terminal_progress if p >= TERMINAL_NEED)
            lines.append(f"Terminals restored {done}/{self.cfg['terminals']}")
        if self.cfg["fragments"]:
            lines.append(f"Fragments {self.fragments_collected}/{self.cfg['fragments']}")
        if self.cfg["reactor"] and self.objectives_done:
            lines.append(f"REACTOR PAD {self.reactor_time:.0f}/{REACTOR_HOLD:.0f}s")
        return lines

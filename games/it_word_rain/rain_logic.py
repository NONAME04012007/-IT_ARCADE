"""IT Word Rain: pure game logic (no Ursina), so it can be unit-tested without a window.

Coordinates are Ursina camera.ui units: x in [-X_LIMIT, X_LIMIT], y from Y_TOP (spawn) down to
Y_BOTTOM (the server floor). A word whose centre reaches Y_BOTTOM is missed.
"""
import random
from collections import deque

from games.it_word_rain.words import LEVEL_WORDS, word_class

Y_TOP = 0.33
Y_BOTTOM = -0.26
X_LIMIT = 0.80
CHAR_W = 0.014            # estimated on-screen width of one character
TILE_PAD = 0.04           # extra tile width around the text

# index = difficulty (0 Beginner, 1 Intermediate, 2 Expert)
SPEED_BASE = (0.070, 0.090, 0.110)      # screen units per second at level 1
SPEED_PER_LEVEL = (0.010, 0.012, 0.013)
SPEED_RAMP = 0.15                       # up to +15% as the level is completed
SPAWN_INTERVAL = (4.0, 3.2, 2.5)
INTERVAL_STEP = 0.25                    # shorter interval per level
MIN_INTERVAL = 1.4
MAX_ACTIVE_BASE = (2, 3, 4)             # +1 every two levels
LIVES = (5, 4, 3)
TARGET_BASE = (8, 10, 12, 14, 16)       # words to complete, per level
TARGET_MULT = (1.0, 1.25, 1.5)
CLASS_ORDER = ("short", "medium", "long")
CLASS_WEIGHTS = ((80, 20, 0), (15, 70, 15), (0, 35, 65))
POINTS_PER_LETTER = 10
CLASS_BONUS = {"short": 0, "medium": 20, "long": 40}
POINTS_MULT = (1.0, 1.25, 1.5)
EARLY_BONUS_MAX = 0.5                   # +50% when a word is cleared right after spawning
LIFE_BONUS = 50
ACCURACY_BONUS = 100
ACCURACY_BONUS_THRESHOLD = 95.0


def level_config(level, difficulty):
    """All numbers that define a level at a difficulty."""
    d = max(0, min(2, difficulty))
    lv = max(1, min(5, level))
    return {
        "speed": SPEED_BASE[d] + SPEED_PER_LEVEL[d] * (lv - 1),
        "interval": max(MIN_INTERVAL, SPAWN_INTERVAL[d] - INTERVAL_STEP * (lv - 1)),
        "max_active": MAX_ACTIVE_BASE[d] + (lv - 1) // 2,
        "lives": LIVES[d],
        "target": max(1, round(TARGET_BASE[lv - 1] * TARGET_MULT[d])),
    }


def word_points(text, difficulty):
    """Base points of a word (without the early-clear bonus)."""
    letters = len(text.replace(" ", ""))
    raw = letters * POINTS_PER_LETTER + CLASS_BONUS[word_class(text)]
    return round(raw * POINTS_MULT[max(0, min(2, difficulty))])


class Word:
    __slots__ = ("id", "text", "key", "cls", "x", "y", "speed", "alive", "half_w")

    def __init__(self, wid, text, x, y):
        self.id = wid
        self.text = text
        self.key = text.lower()
        self.cls = word_class(text)
        self.x = x
        self.y = y
        self.speed = 0.0
        self.alive = True
        self.half_w = len(text) * CHAR_W / 2 + TILE_PAD / 2

    @property
    def width(self):
        return self.half_w * 2


class RainEngine:
    def __init__(self, level, difficulty, seed=None):
        self.level = level
        self.difficulty = max(0, min(2, difficulty))
        self.cfg = level_config(level, self.difficulty)
        self.rng = random.Random(seed)
        self.words = []                 # alive words
        self._next_id = 1
        self.buffer = ""
        self.target = None              # the word currently locked by the typed prefix
        self.score = 0
        self.lives = self.cfg["lives"]
        self.target_count = self.cfg["target"]
        self.completed = 0
        self.missed = 0
        self.keys_total = 0
        self.keys_correct = 0
        self.completed_chars = 0
        self.elapsed = 0.0
        self.spawned = 0
        self.spawn_timer = 0.5
        self.recent = deque(maxlen=12)
        self.finished = False
        self.outcome = None             # "won" | "lost"
        self.scored_ids = set()         # every word id that has ever been scored (no double scoring)

    # ----------------------------------------------------------- derived numbers
    @property
    def keys_wrong(self):
        return self.keys_total - self.keys_correct

    @property
    def progress(self):
        return min(1.0, self.completed / self.target_count)

    def current_speed(self):
        return self.cfg["speed"] * (1.0 + SPEED_RAMP * self.progress)

    def accuracy(self):
        return 100.0 if self.keys_total == 0 else 100.0 * self.keys_correct / self.keys_total

    def wpm(self):
        """Standard typing metric: correctly typed characters / 5 per minute."""
        if self.elapsed <= 0:
            return 0.0
        return (self.completed_chars / 5.0) / (self.elapsed / 60.0)

    def completion_bonus(self):
        """Bonus added when the level is won."""
        bonus = self.lives * LIFE_BONUS
        if self.keys_total > 0 and self.accuracy() >= ACCURACY_BONUS_THRESHOLD:
            bonus += ACCURACY_BONUS
        return bonus

    # ------------------------------------------------------------------ spawning
    def _choose_text(self):
        pool = LEVEL_WORDS[self.level]
        active = {w.key for w in self.words}
        weights = CLASS_WEIGHTS[self.difficulty]
        cls = self.rng.choices(CLASS_ORDER, weights=weights)[0]
        banned = active | set(self.recent)
        starts = {w.key[0] for w in self.words}

        def candidates(wanted):
            return [t for t in pool if (wanted is None or word_class(t) == wanted)
                    and t.lower() not in banned]

        for wanted in (cls, None):
            cands = candidates(wanted)
            fresh = [t for t in cands if t[0].lower() not in starts]
            if fresh or cands:
                return self.rng.choice(fresh or cands)
        # whole pool is on screen or recent: allow repeats of recent words, never of active ones
        cands = [t for t in pool if t.lower() not in active]
        return self.rng.choice(cands) if cands else self.rng.choice(pool)

    def _choose_x(self, half_w):
        lo, hi = -X_LIMIT + half_w, X_LIMIT - half_w
        x = self.rng.uniform(lo, hi)
        for _ in range(12):
            clash = any(w.y > Y_TOP - 0.16 and abs(x - w.x) < half_w + w.half_w + 0.02
                        for w in self.words)
            if not clash:
                break
            x = self.rng.uniform(lo, hi)
        return x

    def spawn(self, text=None, x=None):
        """Create one falling word (tests may force text/x). Returns the Word."""
        text = text or self._choose_text()
        w = Word(self._next_id, text, 0.0, Y_TOP)
        self._next_id += 1
        w.x = self._choose_x(w.half_w) if x is None else x
        w.speed = self.current_speed()
        self.words.append(w)
        self.recent.append(w.key)
        self.spawned += 1
        return w

    # ---------------------------------------------------------------------- time
    def tick(self, dt):
        """Advance the rain. Returns events: ("spawn", w), ("miss", w), ("lost",), ("won",)."""
        events = []
        if self.finished:
            return events
        self.elapsed += dt
        speed = self.current_speed()
        for w in list(self.words):
            w.speed = speed
            w.y -= speed * dt
            if w.y <= Y_BOTTOM:
                self._miss(w, events)
                if self.finished:
                    return events
        # spawn only words that are still needed to reach the target
        self.spawn_timer -= dt
        if not self.words:
            self.spawn_timer = min(self.spawn_timer, 0.3)
        while (self.spawn_timer <= 0 and len(self.words) < self.cfg["max_active"]
               and self.completed + len(self.words) < self.target_count):
            events.append(("spawn", self.spawn()))
            self.spawn_timer += self.cfg["interval"]
            if self.spawn_timer <= 0:
                self.spawn_timer = self.cfg["interval"]
        return events

    def _miss(self, w, events):
        if not w.alive:
            return
        w.alive = False
        self.words.remove(w)
        self.missed += 1
        self.lives -= 1
        events.append(("miss", w))
        self._retarget_after_removal(w)
        if self.lives <= 0:
            self.lives = 0
            self.finished = True
            self.outcome = "lost"
            events.append(("lost",))

    # -------------------------------------------------------------------- typing
    def _matches(self, prefix):
        found = [w for w in self.words if w.alive and w.key.startswith(prefix)]
        found.sort(key=lambda w: w.y)          # lowest (most urgent) first
        return found

    def _retarget_after_removal(self, removed):
        if self.target is removed or (self.target is not None and not self.target.alive):
            matches = self._matches(self.buffer) if self.buffer else []
            if matches:
                self.target = matches[0]
            else:
                self.buffer = ""
                self.target = None

    def type_char(self, ch):
        """Feed one typed character. Returns events: ("key",) ("wrong", ch) ("complete", w, points)
        ("won",). Characters that are not printable are ignored."""
        events = []
        if self.finished or not isinstance(ch, str) or len(ch) != 1 or ch < " " or ch == "\x7f":
            return events
        ch = ch.lower()
        if ch == " " and not self.buffer:
            return events                      # leading spaces are ignored, not counted as errors
        candidate = self.buffer + ch
        self.keys_total += 1
        matches = self._matches(candidate)
        if not matches:
            events.append(("wrong", ch))
            return events
        self.keys_correct += 1
        self.buffer = candidate
        exact = [w for w in matches if w.key == candidate]
        if exact:
            self._complete(exact[0], events)
            return events
        if self.target is None or not self.target.alive or not self.target.key.startswith(candidate):
            self.target = matches[0]
        events.append(("key",))
        return events

    def backspace(self):
        if not self.buffer or self.finished:
            return
        self.buffer = self.buffer[:-1]
        if not self.buffer:
            self.target = None
            return
        if self.target is None or not self.target.alive or not self.target.key.startswith(self.buffer):
            matches = self._matches(self.buffer)
            self.target = matches[0] if matches else None

    def _complete(self, w, events):
        if not w.alive or w.id in self.scored_ids:
            return                              # a word can only ever be scored once
        w.alive = False
        self.scored_ids.add(w.id)
        self.words.remove(w)
        span = Y_TOP - Y_BOTTOM
        remaining = max(0.0, min(1.0, (w.y - Y_BOTTOM) / span))
        base = word_points(w.text, self.difficulty)
        points = base + round(base * EARLY_BONUS_MAX * remaining)
        self.score += points
        self.completed += 1
        self.completed_chars += len(w.text)
        self.buffer = ""
        self.target = None
        events.append(("complete", w, points))
        if self.completed >= self.target_count:
            self.finished = True
            self.outcome = "won"
            events.append(("won",))

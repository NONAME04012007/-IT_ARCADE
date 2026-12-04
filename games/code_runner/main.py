"""GAME 09 - CODE RUNNER: a retro pixel-art side-scrolling platformer inside the Ursina app.

Rules and physics live in physics.RunnerWorld (pure Python); level layouts in levels.py. This file
draws the world with plain coloured quads (original pixel art, no external assets), follows the player
with an orthographic camera and connects the world to BaseGame (HUD, pause, results, scoring, saves).
"""
import random

from ursina import Entity, Vec3, camera, held_keys, window

from config import DIFFICULTIES
from core.game_base import BaseGame
from core.ui_manager import HeartIcon, bar, col, format_time, label
from games.code_runner.levels import build_level
from games.code_runner.physics import ITEM_KINDS, ITEM_ORDER, RunnerWorld
from games.code_runner.story import INFO

PX = 0.08                      # one sprite pixel in world units
CAM_FOV = 16                   # orthographic view height in world units
LIFE_PENALTY = 25
TIME_BONUS_PER_SECOND = 5
LIFE_BONUS = 50
PALETTE = {"H": "#2b2d42", "S": "#f2c9a0", "E": "#111827", "T": "#22d3ee", "B": "#a855f7",
           "b": "#7e22ce", "J": "#3b82f6", "K": "#f5f8ff"}
_TOP = ["...HHHH...", "..HHHHHH..", "..HSSSES..", "..HSSSSS..", ".BBTTTTT.."]
_ARMS = ["BBbTTTTTS.", "BBbTTTTT..", "BBbTTTTT..", ".bb.JJJJ..", "...JJJJJ.."]
FRAMES = {
    "idle": _TOP + _ARMS + ["...JJ.JJ..", "...JJ.JJ..", "..KKK.KKK."],
    "run_a": _TOP + _ARMS + ["..JJ...JJ.", ".JJ.....JJ", ".KK.....KK"],
    "run_b": _TOP + _ARMS + ["....JJJ...", "....JJJ...", "...KKKKK.."],
    "jump": _TOP + [".bbTTTTTSS", "BBbTTTTT..", "BBbTTTTT..", ".bb.JJJJ..", "..JJJJJJ.."]
            + [".JJJ..JJJ.", ".KKK..KKK.", ".........."],
}


def sprite_runs(rows, mirror=False):
    """Horizontal runs of equal colour: [(first_col, length, colour_key, row)]."""
    runs = []
    for r, row in enumerate(rows):
        row = row[::-1] if mirror else row
        c = 0
        while c < len(row):
            ch = row[c]
            if ch == ".":
                c += 1
                continue
            e = c
            while e < len(row) and row[e] == ch:
                e += 1
            runs.append((c, e - c, ch, r))
            c = e
    return runs


def _quad(parent, x, y, w, h, color_name, z=0.0, alpha=1.0, rot=0.0):
    e = Entity(parent=parent, model="quad", position=Vec3(x, y, z), scale=(w, h),
               color=col(color_name, alpha))
    if rot:
        e.rotation_z = rot
    return e


class CodeRunnerGame(BaseGame):
    INFO = INFO

    # ------------------------------------------------------------------ setup
    def initialize(self):
        self.world = None
        self.lv = None
        self.theme = None
        self.play_ui = None
        self.player_groups = {}
        self.player_key = None
        self.plat_views = []
        self.haz_views = []
        self.item_views = []
        self.cp_flags = []
        self.gate_flag = None
        self.bg = None
        self.stars = None
        self.hearts = []
        self.progress_bar = None
        self._jump_req = False
        self._last_hud = None
        self._last_lives = None
        self.cam_x = self.cam_y = 0.0

    def teardown_level(self):
        self.plat_views, self.haz_views, self.item_views = [], [], []
        self.cp_flags, self.player_groups, self.hearts = [], {}, []
        self.player_key = None

    # ------------------------------------------------------------ level build
    def build_level(self, level):
        self.lv = build_level(level, self.difficulty)
        self.world = RunnerWorld(self.lv, self.difficulty)
        self.theme = self.lv.theme
        self._jump_req = False
        self._last_hud = self._last_lives = None
        window.color = col(self.theme["sky"])
        camera.orthographic = True
        camera.fov = CAM_FOV
        self.cam_x, self.cam_y = max(9.0, self.lv.start[0]), 5.0
        camera.position = Vec3(self.cam_x, self.cam_y, -20)
        self._build_background()
        self._build_platforms()
        self._build_hazards()
        self._build_items()
        self._build_markers()
        self._build_player()
        self._build_play_ui()

    def _build_background(self):
        rng = random.Random(self.lv.number * 7919)
        t = self.theme
        self.bg = Entity(parent=self.root)
        x = -16.0
        while x < 110:
            w, h = rng.uniform(2.5, 5.5), rng.uniform(3, 9)
            far = rng.random() < 0.5
            _quad(self.bg, x + w / 2, -4 + h / 2, w, h, t["far"] if far else t["mid"], z=8 if far else 6)
            if t["deco"] in ("city", "cyber", "grid", "factory"):
                for k in range(int(h // 2)):
                    _quad(self.bg, x + w / 2, -3 + k * 2, w * 0.3, 0.3, t["accent"], z=5.5, alpha=0.5)
            x += w + rng.uniform(0.3, 2.0)
        self.stars = Entity(parent=self.root)
        for _ in range(26):
            _quad(self.stars, rng.uniform(-10, 70), rng.uniform(1, 13), rng.choice((0.12, 0.2)),
                  rng.choice((0.12, 0.2)), "#ffffff" if t["deco"] == "campus" else t["accent"],
                  z=9, alpha=0.55)

    def _build_platforms(self):
        t = self.theme
        self.plat_views = []
        for pl in self.world.platforms:
            holder = Entity(parent=self.root, position=Vec3(pl.left, pl.top, 0))
            body, top = t["body"], t["top"]
            if pl.kind == "falling":
                body, top = "#b45309", "#fbbf24"
            elif pl.kind == "moving":
                body, top = "#475569", t["accent"]
            elif pl.kind == "oneway":
                body = t["body"]
            _quad(holder, pl.w / 2, -pl.h / 2, pl.w, pl.h, body)
            _quad(holder, pl.w / 2, -0.12, pl.w, 0.26, top, z=-0.05)
            if pl.kind == "solid":
                for i in range(1, int(pl.w // 3) + 1):
                    _quad(holder, i * 3 - 1.0, -0.7, 0.3, 0.3, "#000000", z=-0.02, alpha=0.18)
            elif pl.kind == "moving":
                for fx in (0.25, pl.w - 0.25):
                    _quad(holder, fx, -0.25, 0.18, 0.18, "#fbbf24", z=-0.1)
            self.plat_views.append((pl, holder))

    def _build_hazards(self):
        self.haz_views = []
        for hz in self.world.hazards:
            holder = Entity(parent=self.root, position=Vec3(hz.x, hz.y, -0.2))
            view = {"hz": hz, "holder": holder}
            if hz.kind == "spike":
                n = max(1, round(hz.w / 0.85))
                for i in range(n):
                    _quad(holder, (i - (n - 1) / 2) * 0.85, -0.12, 0.62, 0.62, "#ff4d5e", z=0.25, rot=45)
                    _quad(holder, (i - (n - 1) / 2) * 0.85, -0.04, 0.3, 0.3, "#fecaca", z=0.2, rot=45)
            elif hz.kind == "bug":
                _quad(holder, 0, -0.05, 0.8, 0.5, "#a855f7")
                _quad(holder, 0, 0.18, 0.5, 0.25, "#7e22ce")
                for ex in (-0.15, 0.15):
                    _quad(holder, ex, 0.2, 0.12, 0.12, "#ffffff", z=-0.05)
                view["legs"] = [_quad(holder, lx, -0.36, 0.14, 0.14, "#22d3ee") for lx in (-0.3, 0.0, 0.3)]
            elif hz.kind == "flame":
                view["on"] = Entity(parent=holder)
                _quad(view["on"], 0, 0, 0.9, 2.2, "#ff6a00", alpha=0.95)
                _quad(view["on"], 0, -0.2, 0.5, 1.6, "#fbbf24")
                view["off"] = Entity(parent=holder)
                _quad(view["off"], 0, 0, 0.9, 2.2, "#ff6a00", alpha=0.12)
                _quad(view["off"], 0, -1.0, 0.9, 0.2, "#ff6a00", alpha=0.6)
            elif hz.kind == "orb":
                _quad(holder, 0, 0, 0.8, 0.8, "#a855f7", rot=45)
                _quad(holder, 0, 0, 0.4, 0.4, "#22d3ee", z=-0.05, rot=45)
            self.haz_views.append(view)

    def _build_items(self):
        self.item_views = []
        for it in self.world.items:
            h = Entity(parent=self.root, position=Vec3(it.x, it.y, -0.3))
            k = it.kind
            if k == "coin":
                _quad(h, 0, 0, 0.5, 0.5, "#fbbf24", rot=45)
                _quad(h, 0, 0, 0.26, 0.26, "#fde68a", z=-0.02, rot=45)
            elif k == "usb":
                _quad(h, 0, 0, 0.5, 0.28, "#cbd5e1")
                _quad(h, 0.33, 0, 0.18, 0.2, "#94a3b8")
                _quad(h, -0.1, 0, 0.1, 0.1, "#34d399", z=-0.02)
            elif k == "ram":
                _quad(h, 0, 0, 0.72, 0.3, "#16a34a")
                _quad(h, 0, -0.12, 0.64, 0.06, "#fbbf24", z=-0.02)
                for cx in (-0.2, 0.0, 0.2):
                    _quad(h, cx, 0.04, 0.14, 0.1, "#0f172a", z=-0.02)
            elif k == "cpu":
                _quad(h, 0, 0, 0.58, 0.58, "#fbbf24")
                _quad(h, 0, 0, 0.44, 0.44, "#1e293b", z=-0.02)
                _quad(h, 0, 0, 0.18, 0.18, "#22d3ee", z=-0.04)
            else:
                _quad(h, 0, 0, 0.55, 0.55, "#22d3ee", rot=45)
                _quad(h, 0, 0, 0.22, 0.22, "#ffffff", z=-0.02, rot=45)
            self.item_views.append((it, h))

    def _build_markers(self):
        self.cp_flags = []
        for x, y in self.lv.checkpoints:
            _quad(self.root, x, y + 0.8, 0.08, 1.6, "#cbd5e1", z=0.2)
            self.cp_flags.append(_quad(self.root, x + 0.28, y + 1.35, 0.5, 0.32, "#94a3b8", z=0.15))
        fx, fy = self.lv.finish_x, self.lv.finish_y
        for gx in (fx, fx + 1.8):
            _quad(self.root, gx, fy + 1.6, 0.28, 3.2, "#e2e8f0", z=0.2)
        _quad(self.root, fx + 0.9, fy + 3.2, 2.1, 0.3, "#fbbf24", z=0.2)
        for i in range(6):
            for j in range(2):
                _quad(self.root, fx + 0.3 + i * 0.26, fy + 2.7 + j * 0.26, 0.26, 0.26,
                      "#ffffff" if (i + j) % 2 else "#111827", z=0.1)
        self.gate_flag = _quad(self.root, fx + 0.9, fy + 1.0, 1.2, 1.6, "#34d399", z=0.3, alpha=0.18)

    def _build_player(self):
        self.player_groups = {}
        for facing in (1, -1):
            for name, rows in FRAMES.items():
                g = Entity(parent=self.root, enabled=False)
                for c0, ln, ch, r in sprite_runs(rows, mirror=facing < 0):
                    _quad(g, (c0 + ln / 2 - 5) * PX, (len(rows) - r - 0.5) * PX, ln * PX, PX,
                          PALETTE[ch], z=-1)
                self.player_groups[(facing, name)] = g
        self.player_key = None

    def _build_play_ui(self):
        c = self.play_ui = Entity(parent=self.screen)
        label(c, "LIVES", 0.57, 0.405, 0.8, "muted", origin=(0.5, 0))
        self.hearts = [HeartIcon(c, 0.62 + i * 0.045, 0.405, size=0.035)
                       for i in range(self.world.max_lives)]
        label(c, "FINISH", 0.02, 0.405, 0.7, "muted", origin=(0.5, 0))
        self.progress_bar = bar(c, 0.22, 0.405, 0.36, 0.014, 0.0, fill="good")

    # ------------------------------------------------------------------ input
    def handle_key(self, key):
        if key == "space":
            self._jump_req = True

    def _move_input(self):
        right = held_keys["d"] or held_keys["right arrow"]
        left = held_keys["a"] or held_keys["left arrow"]
        return (1 if right else 0) - (1 if left else 0)

    # ----------------------------------------------------------------- frames
    def tick(self, dt):
        w = self.world
        if w is None:
            return
        jump, self._jump_req = self._jump_req, False
        events = w.update(dt, self._move_input(), jump)
        self._handle_events(events)
        if self.state != "playing":
            return
        self._sync(dt)
        self._update_hud()

    def _handle_events(self, events):
        w = self.world
        for ev in events:
            k = ev[0]
            if k == "collect":
                it = ev[1]
                self.level_score += it.points
                self.level_correct += 1
                self.popup(f"+{it.points}", "gold", 0.0, 0.30)
                self.sound("correct")
            elif k == "stomp":
                self.level_score += 100
                self.level_correct += 1
                self.popup("+100 BUG SQUASHED", "good", 0.0, 0.30)
                self.sound("capture")
            elif k == "jump":
                self.sound("swing")
            elif k == "checkpoint":
                self.popup("CHECKPOINT", "cyan", 0.0, 0.25)
                self.sound("unlock")
            elif k == "lost_life":
                self.penalize(LIFE_PENALTY)
                self.popup("LIFE LOST", "danger", 0.0, 0.22)
                self.cam_x = max(9.0, w.px)
        if w.finished and self.state == "playing":
            bonus = max(0, int(self.level_info["target_time"] - self.time_used)) * TIME_BONUS_PER_SECOND \
                + w.lives * LIFE_BONUS
            self.complete_level(self.level_info["edu"], bonus=bonus)
        elif w.game_over and self.state == "playing":
            self.fail_level("You ran out of lives. Reach the finish gate with at least one life left.",
                            self.level_info["edu"])

    # --------------------------------------------------------------- drawing
    def _sync(self, dt):
        w = self.world
        t = w.t
        for pl, holder in self.plat_views:
            if pl.dynamic:
                holder.enabled = pl.present
                holder.position = Vec3(pl.left + getattr(pl, "shake", 0.0), pl.top, 0)
        for v in self.haz_views:
            hz, holder = v["hz"], v["holder"]
            holder.enabled = hz.alive
            holder.position = Vec3(hz.x, hz.y, -0.2)
            if hz.kind == "flame":
                v["on"].enabled = hz.active
                v["off"].enabled = not hz.active
            elif hz.kind == "bug":
                for i, leg in enumerate(v["legs"]):
                    leg.y = -0.36 + (0.05 if (int(t * 8) + i) % 2 else 0.0)
        for it, h in self.item_views:
            if it.taken:
                h.enabled = False
            else:
                h.y = it.y + 0.08 * ((t * 3 + it.x) % 6.283 - 3.14) / 3.14
        for i, flag in enumerate(self.cp_flags):
            flag.color = col("good" if i <= w.checkpoint else "muted")
        self.gate_flag.color = col("good", 0.55 if w.progress > 0.9 else 0.18)
        # player sprite
        if not w.on_ground:
            frame = "jump"
        elif w.moving:
            frame = "run_a" if int(t * 10) % 2 else "run_b"
        else:
            frame = "idle"
        key = (w.facing, frame)
        if key != self.player_key:
            if self.player_key is not None:
                self.player_groups[self.player_key].enabled = False
            self.player_groups[key].enabled = True
            self.player_key = key
        g = self.player_groups[key]
        g.position = Vec3(w.px, w.py, 0)
        g.visible = not (w.invuln > 0 and int(w.invuln * 10) % 2 == 0)
        # camera follows smoothly
        tx = min(max(9.0, w.px + 2.0 * w.facing), max(9.0, self.lv.length - 9.0))
        ty = max(5.0, w.py + 2.5)
        k = min(1.0, 5.0 * dt)
        self.cam_x += (tx - self.cam_x) * k
        self.cam_y += (ty - self.cam_y) * k
        camera.position = Vec3(self.cam_x, self.cam_y, -20)
        self.bg.x = self.cam_x * 0.5
        self.stars.x = self.cam_x * 0.8

    def _update_hud(self):
        w = self.world
        stats = (w.lives, w.items_collected, int(w.progress * 100))
        if stats != self._last_hud:
            self._last_hud = stats
            self.set_status(f"{DIFFICULTIES[self.difficulty]}   Lives {w.lives}   "
                            f"Items {w.items_collected}/{w.items_total}   Progress {stats[2]}%")
            self.progress_bar(w.progress)
        if w.lives != self._last_lives:
            self._last_lives = w.lives
            for i, heart in enumerate(self.hearts):
                heart.set_alive(i < w.lives)

    # ---------------------------------------------------------------- results
    def result_rows(self, success):
        a = self.arcade
        w = self.world
        if w is None:
            return super().result_rows(success)
        kinds = "  ".join(f"{ITEM_KINDS[k][1].split()[0]} {w.collected[k]}" for k in ITEM_ORDER)
        return [
            ("FINAL SCORE", f"{self.level_score}" + ("   NEW BEST!" if self._improved else "")),
            ("BEST SCORE (level / game)",
             f"{a.scores.level_best(self.game_id, self.level)} / {a.scores.game_best(self.game_id)}"),
            ("ITEMS COLLECTED", f"{w.items_collected} of {w.items_total}"),
            ("ITEM TYPES", kinds),
            ("COMPLETION TIME", f"{format_time(self.time_used)}  (target "
                                f"{format_time(self.level_info['target_time'])})" if success
             else "level not finished"),
            ("LIVES REMAINING", f"{w.lives} of {w.max_lives}"),
            ("BUGS SQUASHED", str(w.stomps)),
        ]

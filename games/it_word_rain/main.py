"""GAME 08 - IT WORD RAIN: a typing game. IT words fall; type each one before it hits the floor.

Game rules live in rain_logic.RainEngine (pure Python). This file only draws the words, reads the
keyboard and connects the engine to the shared BaseGame flow (HUD, pause, results, scoring, saves).

Keyboard: real typed characters come from core.text_capture (Panda3D 'keystroke' event). If that is
unavailable, single-character key names from Ursina's input() are used instead. The capture is stopped
on pause, when the level ends and on teardown, so it never leaks into other screens.
"""
from ursina import Entity, Vec3, destroy

from config import DIFFICULTIES
from core.game_base import BaseGame
from core.text_capture import TextCapture
from core.ui_manager import HeartIcon, Z_BORDER, Z_PANEL, bar, col, format_time, label, panel
from games.it_word_rain.rain_logic import TILE_PAD, Y_BOTTOM, RainEngine
from games.it_word_rain.story import INFO

TEXT_SCALE = 1.15
TILE_H = 0.052
CLASS_BORDER = {"short": "cyan", "medium": "blue", "long": "purple"}
TYPE_Y = -0.36
TYPE_LABEL_Y = TYPE_Y - 0.015


class ItWordRainGame(BaseGame):
    INFO = INFO

    # ------------------------------------------------------------------ setup
    def initialize(self):
        self.capture = TextCapture()
        self.engine = None
        self.sprites = {}            # word id -> dict(holder, border, base, typed)
        self.play_ui = None
        self.hearts = []
        self.type_text = None
        self.type_info = None
        self.type_border = None
        self.progress_bar = None
        self.floor_line = None
        self.floor_flash = 0.0
        self.key_flash = 0.0
        self._last_hud = None
        self._last_typing = None
        self._last_lives = None

    def teardown_level(self):
        self.capture.stop()
        self.sprites = {}
        self.hearts = []

    # ------------------------------------------------------------ level build
    def build_level(self, level):
        self.capture.stop()
        self.engine = RainEngine(level, self.difficulty)
        self.sprites = {}
        self.floor_flash = self.key_flash = 0.0
        self._last_hud = self._last_typing = self._last_lives = None
        c = self.play_ui = Entity(parent=self.screen)
        # play field and the red "server floor" line
        panel(c, 0, 0.035, 1.72, 0.68, fill="bg", border="blue", alpha=0.45)
        self.floor_line = Entity(parent=c, model="quad", position=Vec3(0, Y_BOTTOM - 0.025, Z_PANEL - 0.05),
                                 scale=(1.70, 0.008), color=col("danger", 0.9))
        label(c, "SERVER FLOOR", -0.84, Y_BOTTOM - 0.05, 0.55, "danger", origin=(-0.5, 0))
        # lives (top right, under the shared HUD bar)
        label(c, "LIVES", 0.57, 0.405, 0.8, "muted", origin=(0.5, 0))
        self.hearts = [HeartIcon(c, 0.62 + i * 0.045, 0.405, size=0.035)
                       for i in range(self.engine.cfg["lives"])]
        # typing box
        self.type_border = Entity(parent=c, model="quad", position=Vec3(0, TYPE_Y, Z_BORDER),
                                  scale=(0.906, 0.071), color=col("cyan", 0.9))
        Entity(parent=c, model="quad", position=Vec3(0, TYPE_Y, Z_PANEL), scale=(0.9, 0.065),
               color=col("panel", 0.97))
        label(c, "TYPE:", -0.43, TYPE_LABEL_Y, 0.8, "muted", origin=(-0.5, 0))
        self.type_text = label(c, "", -0.36, TYPE_LABEL_Y, 1.4, "text", origin=(-0.5, 0))
        self.type_info = label(c, "", 0.43, TYPE_LABEL_Y, 0.75, "muted", origin=(0.5, 0))
        self.progress_bar = bar(c, 0, TYPE_Y - 0.045, 0.9, 0.01, 0.0, fill="good")
        self.capture.start(self._on_char)

    # ------------------------------------------------------------------ input
    def _on_char(self, ch):
        """Real typed character (from the keystroke event)."""
        if self.state != "playing" or self.paused or self.engine is None:
            return
        self._apply(self.engine.type_char(ch))

    def handle_key(self, key):
        if self.engine is None:
            return
        if key == "backspace":
            self.engine.backspace()
            return
        if self.capture.active:
            return          # characters already arrive through the keystroke event: never count twice
        if key == "space":
            key = " "
        if len(key) == 1:
            self._apply(self.engine.type_char(key))

    def on_pause(self):
        self.capture.stop()

    def on_resume(self):
        if self.state == "playing":
            self.capture.start(self._on_char)

    # ----------------------------------------------------------------- frames
    def tick(self, dt):
        if self.engine is None:
            return
        self._apply(self.engine.tick(min(dt, 0.1)))
        if self.state != "playing":
            return
        self._sync_sprites()
        self._update_feedback(dt)
        self._update_typing()
        self._update_hud()

    def _apply(self, events):
        """React to engine events (sound, pop-ups, counters), then finish the level if it ended."""
        e = self.engine
        for ev in events:
            kind = ev[0]
            if kind == "complete":
                _, w, points = ev
                self.popup(f"+{points}", "good", max(-0.7, min(0.7, w.x)), max(w.y, Y_BOTTOM + 0.1))
                self.sound("correct")
                self._remove_sprite(w.id)
            elif kind == "miss":
                w = ev[1]
                self.popup("MISSED", "danger", max(-0.7, min(0.7, w.x)), Y_BOTTOM + 0.12)
                self.sound("wrong")
                self.floor_flash = 0.35
                self._remove_sprite(w.id)
            elif kind == "wrong":
                self.sound("hit")
                self.key_flash = 0.25
            elif kind == "key":
                self.sound("type")
        # BaseGame results/profile read these counters
        self.level_score = e.score
        self.level_correct = e.completed
        self.level_incorrect = e.missed + e.keys_wrong
        if e.finished and self.state == "playing":
            self.capture.stop()
            if e.outcome == "won":
                self.complete_level(self.level_info["edu"], bonus=e.completion_bonus())
            else:
                self.fail_level("The data storm got through: the server ran out of integrity "
                                f"({e.missed} words reached the floor).", self.level_info["edu"])

    # --------------------------------------------------------------- drawing
    def _make_sprite(self, w):
        c = self.play_ui
        width = len(w.text) * 0.0122 * TEXT_SCALE + TILE_PAD
        holder = Entity(parent=c, position=Vec3(w.x, w.y, 0))
        border = Entity(parent=holder, model="quad", position=Vec3(0, 0, Z_BORDER - 0.1),
                        scale=(width + 0.006, TILE_H + 0.006), color=col(CLASS_BORDER[w.cls], 0.95))
        Entity(parent=holder, model="quad", position=Vec3(0, 0, Z_PANEL - 0.1),
               scale=(width, TILE_H), color=col("panel_hi", 0.96))
        left = -width / 2 + TILE_PAD / 2
        base = label(holder, w.text, left, 0, TEXT_SCALE, "white", origin=(-0.5, 0))
        typed = label(holder, "", left, 0, TEXT_SCALE, "cyan", origin=(-0.5, 0))
        typed.z = base.z - 0.05
        self.sprites[w.id] = {"holder": holder, "border": border, "base": base, "typed": typed,
                              "shown": 0, "locked": False}

    def _remove_sprite(self, wid):
        s = self.sprites.pop(wid, None)
        if s is not None:
            destroy(s["holder"])

    def _sync_sprites(self):
        e = self.engine
        alive = {w.id for w in e.words}
        for wid in [i for i in self.sprites if i not in alive]:
            self._remove_sprite(wid)
        buffer_len = len(e.buffer)
        for w in e.words:
            if w.id not in self.sprites:
                self._make_sprite(w)
            s = self.sprites[w.id]
            s["holder"].position = Vec3(w.x, w.y, 0)
            locked = w is e.target
            shown = buffer_len if locked else 0
            if shown != s["shown"]:
                s["typed"].text = w.text[:shown]
                s["shown"] = shown
            if locked != s["locked"]:
                s["border"].color = col("gold" if locked else CLASS_BORDER[w.cls], 0.95)
                s["locked"] = locked

    def _update_feedback(self, dt):
        if self.floor_flash > 0:
            self.floor_flash -= dt
        if self.key_flash > 0:
            self.key_flash -= dt
        self.floor_line.color = col("gold" if self.floor_flash > 0 else "danger", 0.9)
        self.type_border.color = col("danger" if self.key_flash > 0 else "cyan", 0.9)

    def _update_typing(self):
        e = self.engine
        state = (e.buffer, e.target.id if e.target is not None else None)
        if state == self._last_typing:
            return
        self._last_typing = state
        self.type_text.text = e.buffer.upper() + "_" if e.buffer else "_"
        if e.target is not None:
            self.type_info.text = f"{len(e.buffer)} / {len(e.target.text)}"
            self.progress_bar(len(e.buffer) / len(e.target.text))
        else:
            self.type_info.text = ""
            self.progress_bar(0.0)

    def _update_hud(self):
        e = self.engine
        stats = (e.completed, e.missed, int(e.accuracy()), int(e.wpm()))
        if stats != self._last_hud:
            self._last_hud = stats
            self.set_status(f"{DIFFICULTIES[self.difficulty]}   Words {e.completed}/{e.target_count}   "
                            f"Missed {e.missed}   Accuracy {stats[2]}%   WPM {stats[3]}")
        if e.lives != self._last_lives:
            self._last_lives = e.lives
            for i, heart in enumerate(self.hearts):
                heart.set_alive(i < e.lives)

    # ---------------------------------------------------------------- results
    def result_rows(self, success):
        a = self.arcade
        e = self.engine
        if e is None:
            return super().result_rows(success)
        return [
            ("FINAL SCORE", f"{self.level_score}" + ("   NEW BEST!" if self._improved else "")),
            ("BEST SCORE (level / game)",
             f"{a.scores.level_best(self.game_id, self.level)} / {a.scores.game_best(self.game_id)}"),
            ("WORDS COMPLETED", f"{e.completed} of {e.target_count}"),
            ("WORDS MISSED", str(e.missed)),
            ("TYPING ACCURACY", f"{e.accuracy():.0f}%  ({e.keys_correct}/{e.keys_total} keys)"),
            ("WORDS PER MINUTE", f"{e.wpm():.0f} WPM"),
            ("TIME USED", f"{format_time(self.time_used)}  (target {format_time(self.level_info['target_time'])})"),
            ("LIVES LEFT", f"{e.lives} of {e.cfg['lives']}"),
        ]

"""Main menu: animated 3D background, profile panel and one card per registered game."""
import math

from ursina import Entity, Vec3, camera, destroy
from ursina import time as utime

from config import APP_SUBTITLE, APP_TITLE, GAME_CARDS, GAME_IDS, TAGLINE
from core import ui_manager as ui
from core.achievement_manager import ACHIEVEMENTS
from core.emblems import build_emblem
from core.settings_screen import SettingsScreen
from core.text_capture import TextCapture
from core.ui_manager import bar, button, clear, col, label, panel

# Card grid: rows of up to 5 cards, every row centred. 9 games -> 5 + 4.
CARD_W, CARD_H = 0.335, 0.345
CARD_STEP = 0.36
ROW_Y = (0.105, -0.29)
ROW_SIZE = 5


def card_positions(count):
    """Centred grid positions for `count` cards (works for any count up to 2 * ROW_SIZE)."""
    positions = []
    remaining = count
    for row in range(2):
        n = min(ROW_SIZE, remaining)
        remaining -= n
        for i in range(n):
            positions.append(((i - (n - 1) / 2) * CARD_STEP, ROW_Y[row]))
    return positions


class MainMenu(Entity):
    def __init__(self, arcade):
        super().__init__()
        self.arcade = arcade
        self.root3d = Entity(parent=self)
        self.ui = ui.ui_root()
        self.content = Entity(parent=self.ui)
        self.overlay = None
        self.settings_screen = None
        self.capture = TextCapture()
        self.editing_name = None
        self.emblems = []
        self.cubes = []
        self.t = 0.0
        self._build_background()
        self.build_main()

    # ------------------------------------------------------------------ 3D bg
    def _build_background(self):
        camera.position = Vec3(0, 3, -14)
        camera.rotation = Vec3(12, 0, 0)
        for i in range(-6, 7):
            Entity(parent=self.root3d, model="cube", position=Vec3(i * 3, -3, 20),
                   scale=(0.03, 0.03, 80), color=col("blue", 0.55))
        for j in range(0, 14):
            Entity(parent=self.root3d, model="cube", position=Vec3(0, -3, -8 + j * 5),
                   scale=(60, 0.03, 0.03), color=col("purple", 0.45))
        for i in range(34):
            c = Entity(parent=self.root3d, model="cube", scale=0.25 + (i % 4) * 0.15,
                       position=Vec3((i * 7) % 26 - 13, (i * 5) % 9 - 2, 6 + (i * 3) % 18),
                       color=col(("cyan", "purple", "blue")[i % 3], 0.65))
            c.base_y = c.y
            c.phase = i * 0.7
            self.cubes.append(c)

    # -------------------------------------------------------------- main screen
    def build_main(self):
        clear(self.content)
        self.emblems = []
        a = self.arcade
        c = self.content
        # header / logo
        label(c, APP_TITLE, -0.86, 0.43, 3.6, "cyan", origin=(-0.5, 0))
        label(c, TAGLINE, -0.86, 0.355, 1.2, "purple", origin=(-0.5, 0))
        label(c, APP_SUBTITLE, -0.86, 0.315, 0.62, "muted", origin=(-0.5, 0))
        self._profile_panel(c)
        for gid, pos in zip(GAME_IDS, card_positions(len(GAME_IDS))):
            self._card(c, gid, *pos)

    def _profile_panel(self, c):
        a = self.arcade
        p = a.profile
        panel(c, 0.18, 0.40, 1.02, 0.18, fill="panel", border="purple", alpha=0.9)
        label(c, f"PLAYER  {p.name}", -0.30, 0.45, 1.0, "text", origin=(-0.5, 0))
        button(c, "RENAME", -0.02, 0.45, 0.11, 0.04, on_click=self.edit_name, text_scale=0.65)
        label(c, f"TOTAL SCORE  {a.scores.total_score}", -0.30, 0.405, 1.05, "gold", origin=(-0.5, 0))
        label(c, f"OVERALL PROGRESS  {int(p.overall_progress * 100)}%", -0.30, 0.365, 0.8, "muted", origin=(-0.5, 0))
        bar(c, -0.12, 0.34, 0.36, 0.014, p.overall_progress, fill="cyan")
        label(c, f"Played {p.games_played}   Completed {p.games_completed}/{len(GAME_IDS)}   "
                 f"Achievements {a.achievements.count}/{len(ACHIEVEMENTS)}", -0.30, 0.32, 0.65, "muted",
              origin=(-0.5, 0))
        button(c, "ACHIEVEMENTS", 0.40, 0.45, 0.22, 0.045, on_click=self.show_achievements, text_scale=0.7)
        button(c, "SETTINGS", 0.40, 0.40, 0.22, 0.045, on_click=self.open_settings, text_scale=0.7)
        button(c, "EXIT", 0.40, 0.35, 0.22, 0.045, on_click=self.arcade.request_quit, text_scale=0.7,
               border_color="danger")

    def _card(self, c, gid, x, y):
        a = self.arcade
        meta = GAME_CARDS[gid]
        p = a.profile
        left = x - CARD_W / 2 + 0.02
        # Keep the menu airy: a quiet card surface and short corner marks replace
        # the full neon rectangle used by the older dashboard-style layout.
        Entity(parent=c, model="quad", position=Vec3(x, y, 0.20),
               scale=(CARD_W, CARD_H), color=col("panel", 0.72))
        self._card_marks(c, x, y, meta["colors"][0])
        label(c, f"{meta['number']:02d}", left, y + CARD_H / 2 - 0.03, 1.4,
              meta["colors"][1], origin=(-0.5, 0))
        e = build_emblem(gid, c, 0.09, (x, y + 0.085, -0.05))
        self.emblems.append(e)
        label(c, meta["title"], x, y + 0.02, 0.75, "text")
        label(c, meta["category"], x, y - 0.002, 0.5, "cyan")
        label(c, ui.wrap(meta["blurb"], 0.27, 0.5), x, y - 0.02, 0.5, "muted", origin=(0, 0.5))
        prog = p.game_progress(gid)
        status = "COMPLETED" if gid in p.data["completed_games"] else (
            "IN PROGRESS" if prog > 0 else "NEW")
        label(c, f"BEST {a.scores.game_best(gid)}", left, y - 0.085, 0.7, "gold", origin=(-0.5, 0))
        label(c, status, x + CARD_W / 2 - 0.02, y - 0.085, 0.6,
              "good" if status == "COMPLETED" else "muted", origin=(0.5, 0))
        bar(c, x, y - 0.108, CARD_W - 0.05, 0.012, prog, fill=meta["colors"][0])
        button(c, "PLAY", x, y - 0.145, 0.2, 0.042, on_click=lambda g=gid: self.play(g),
               border_color=meta["colors"][0], text_scale=0.9)

    @staticmethod
    def _card_marks(parent, x, y, accent):
        """Small corner brackets add definition without boxing in each card."""
        half_w, half_h, length, thickness = CARD_W / 2, CARD_H / 2, 0.035, 0.003
        z = 0.19
        for sx in (-1, 1):
            for sy in (-1, 1):
                Entity(parent=parent, model="quad",
                       position=Vec3(x + sx * (half_w - length / 2), y + sy * (half_h - thickness / 2), z),
                       scale=(length, thickness), color=col(accent, 0.82))
                Entity(parent=parent, model="quad",
                       position=Vec3(x + sx * (half_w - thickness / 2), y + sy * (half_h - length / 2), z),
                       scale=(thickness, length), color=col(accent, 0.82))

    def play(self, gid):
        self.arcade.audio.play("confirm")
        self.arcade.request_game(gid)

    # -------------------------------------------------------------- sub screens
    def _clear_overlay(self):
        if self.overlay is not None:
            destroy(self.overlay)
            self.overlay = None

    def open_settings(self):
        self._clear_overlay()
        self.settings_screen = SettingsScreen(self.ui, self.arcade, self._settings_closed)

    def _settings_closed(self):
        self.settings_screen = None

    def show_achievements(self):
        self._clear_overlay()
        o = Entity(parent=self.ui, position=Vec3(0, 0, -0.2))
        self.overlay = o
        panel(o, 0, 0, 1.2, 0.8, fill="bg2", border="gold", alpha=0.97)
        label(o, "ACHIEVEMENTS", 0, 0.33, 2.0, "gold")
        y = 0.22
        for aid, (title, desc) in ACHIEVEMENTS.items():
            got = self.arcade.achievements.is_unlocked(aid)
            label(o, ("[X] " if got else "[ ] ") + title, -0.52, y, 1.0, "good" if got else "muted", origin=(-0.5, 0))
            label(o, desc, -0.52, y - 0.03, 0.7, "text" if got else "muted", origin=(-0.5, 0))
            if got:
                label(o, self.arcade.achievements.data["unlocked"][aid], 0.52, y, 0.65, "muted", origin=(0.5, 0))
            y -= 0.095
        button(o, "BACK", 0, -0.35, 0.3, 0.06, on_click=self._clear_overlay)

    # ------------------------------------------------------------ name editing
    def edit_name(self):
        self._clear_overlay()
        self.editing_name = ""
        o = Entity(parent=self.ui, position=Vec3(0, 0, -0.2))
        self.overlay = o
        panel(o, 0, 0, 0.9, 0.35, fill="bg2", border="cyan", alpha=0.98)
        label(o, "ENTER YOUR NICKNAME", 0, 0.11, 1.4, "cyan")
        self.name_label = label(o, "_", 0, 0.02, 1.8, "text")
        label(o, "Type, then press ENTER  (ESC to cancel, max 16 characters)", 0, -0.07, 0.7, "muted")
        button(o, "OK", 0, -0.13, 0.2, 0.05, on_click=self._commit_name)
        self.capture.start(self._on_char)

    def _on_char(self, ch):
        if self.editing_name is not None and len(self.editing_name) < 16 and (ch.isalnum() or ch in " _-"):
            self.editing_name += ch
            self.name_label.text = self.editing_name + "_"

    def _commit_name(self):
        if self.editing_name:
            self.arcade.profile.set_name(self.editing_name)
        self._end_edit()
        self.build_main()

    def _end_edit(self):
        self.editing_name = None
        self.capture.stop()
        self._clear_overlay()

    def input(self, key):
        if self.editing_name is not None:
            if key == "enter":
                self._commit_name()
            elif key == "escape":
                self._end_edit()
            elif key == "backspace":
                self.editing_name = self.editing_name[:-1]
                self.name_label.text = self.editing_name + "_"

    # -------------------------------------------------------------------- loop
    def update(self):
        dt = utime.dt
        self.t += dt
        for e in self.emblems:
            e.rotation_y += 40 * dt
        for cube in self.cubes:
            cube.y = cube.base_y + math.sin(self.t + cube.phase) * 0.6
            cube.rotation_y += 20 * dt
        camera.x = math.sin(self.t * 0.15) * 2.0

    def close(self):
        self.capture.stop()
        destroy(self.ui)
        destroy(self.root3d)
        destroy(self)

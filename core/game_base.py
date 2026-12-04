"""BaseGame: the shared flow every IT ARCADE mini-game plugs into.

Flow:  intro pages -> launch screen (difficulty / level) -> mission briefing ->
       gameplay (HUD, pause) -> results or game over -> next level / replay / return.

A game subclass provides INFO (story, characters, levels, ...) and implements:
    build_level(level)   create the level's 3D world + any game UI (children of self.root / self.ui)
    tick(dt)             per-frame gameplay while playing and not paused
    handle_key(key)      key presses while playing and not paused
    teardown_level()     optional: release game-specific state
and calls self.award / self.penalize / self.use_hint / self.say for scoring+feedback,
and self.complete_level(lesson) / self.fail_level(reason, lesson) to finish a level.

Isolation: each game owns its own root Entity and UI container and never touches
another game's state; shutdown() destroys everything it created.
"""
from ursina import (Entity, Text, Vec3, camera, destroy, mouse, scene, window)
from ursina import time as utime

from config import DIFFICULTIES, LEVELS_PER_GAME
from core import ui_manager as ui
from core.emblems import build_emblem
from core.fx import FxSystem, configure_shading
from core.settings_screen import SettingsScreen
from core.ui_manager import button, clear, col, format_time, label, panel, wrap


class BaseGame(Entity):
    INFO = {}
    MOUSE_LOCK = False  # True for games with mouse-look gameplay

    # ------------------------------------------------------------------ setup
    def __init__(self, arcade):
        super().__init__()
        self.arcade = arcade
        self.info = self.INFO
        self.game_id = self.INFO["id"]
        self.root = Entity(parent=self)
        self.ui = ui.ui_root()
        self.fx = FxSystem(self.root, arcade.settings)
        self.screen = Entity(parent=self.ui)
        self.state = "idle"          # idle|intro|brief|playing|results|gameover|closed
        self.paused = False
        self.level = 1
        self.difficulty = arcade.profile.difficulty(self.game_id)
        self.level_score = 0
        self.level_correct = self.level_incorrect = self.level_hints = 0
        self.time_used = 0.0
        self.msg_timer = 0.0
        self.hud = {}
        self._popups = []
        self._page = 0
        self._reveal = 0.0
        self._reveal_text = None
        self._reveal_full = ""
        self._emblems = []
        self._pause_entity = None
        self._settings_screen = None
        self._pending_ui_action = None
        self._improved = False
        self.initialize()

    # hooks (override) ---------------------------------------------------------
    def initialize(self):
        """One-time game-specific setup (independent init method)."""

    def build_level(self, level):
        raise NotImplementedError

    def tick(self, dt):
        pass

    def handle_key(self, key):
        pass

    def teardown_level(self):
        pass

    def on_resume(self):
        pass

    def on_pause(self):
        """Called right after the pause menu opens (stop keyboard capture, sounds, ...)."""

    def result_rows(self, success):
        """(label, value) rows of the results screen. Games may override to show their own stats."""
        a = self.arcade
        return [
            ("LEVEL SCORE", f"{self.level_score}" + ("   NEW BEST!" if self._improved else "")),
            ("GAME TOTAL (best of each level)", f"{a.scores.game_best(self.game_id)}"),
            ("ACCURACY / COMPLETION", f"{self._accuracy():.0f}%" if success else "mission not completed"),
            ("TIME USED", f"{format_time(self.time_used)}  (target {format_time(self.level_info['target_time'])})"),
            ("CORRECT ACTIONS", str(self.level_correct)),
            ("INCORRECT ACTIONS", str(self.level_incorrect)),
            ("HINTS USED", str(self.level_hints)),
        ]

    # convenience --------------------------------------------------------------
    @property
    def settings(self):
        return self.arcade.settings

    @property
    def level_info(self):
        return self.info["levels"][self.level - 1]

    def diff(self, beginner, intermediate, expert):
        return (beginner, intermediate, expert)[self.difficulty]

    def sound(self, name):
        self.arcade.audio.play(name)

    # ------------------------------------------------------------- environment
    def setup_environment(self, sky_hex, sun_hex="#ffffff", ambient_hex="#556699",
                          fog_hex=None, fog_range=(30, 90)):
        """Sky colour, lights, optional fog. Lights are children of the game root."""
        window.color = col(sky_hex)
        try:
            from ursina.lights import AmbientLight, DirectionalLight
            shadows = self.settings.quality_index >= 2
            DirectionalLight(parent=self.root, shadows=shadows, color=col(sun_hex),
                             rotation=Vec3(50, -35, 0))
            AmbientLight(parent=self.root, color=col(ambient_hex))
        except Exception as exc:
            print(f"[{self.game_id}] lights unavailable: {exc}")
        try:
            if fog_hex:
                scene.fog_color = col(fog_hex)
                scene.fog_density = fog_range
        except Exception:
            pass

    def reset_camera(self):
        camera.parent = scene
        camera.position = Vec3(0, 0, -20)
        camera.rotation = Vec3(0, 0, 0)
        try:
            camera.orthographic = False  # a 2D game (Code Runner) switches it on; never leak it
            camera.fov = 90
        except Exception:
            pass

    # -------------------------------------------------------------------- open
    def open(self):
        """Called by the arcade manager when the player selects this game."""
        configure_shading(self.settings.quality_index)
        self.arcade.profile.mark_started(self.game_id)
        for aid in self.arcade.achievements.evaluate_started(self.arcade.profile):
            self._toast_achievement(aid)
        self.arcade.audio.play_music(self.game_id)
        self.reset_camera()
        self.setup_environment(self.info["theme"]["bg"])
        self.build_backdrop()
        self.show_intro_page(0)

    def build_backdrop(self):
        """3D scene behind the intro screens. Games may override for a richer one."""
        r = Entity(parent=self.root)
        ring_color = self.info["theme"]["primary"]
        for i in range(14):
            Entity(parent=r, model="cube", color=col(ring_color, 0.5),
                   position=Vec3((i % 7 - 3) * 3, (i // 7 - 0.5) * 3, 8 + (i % 3) * 2),
                   scale=0.5, rotation=Vec3(i * 20, i * 30, 0))
        self._backdrop = r

    # ------------------------------------------------------------------ frames
    def _clear_screen(self):
        self._popups.clear()
        self._reveal = 0.0
        self._reveal_full = ""
        self._reveal_text = None
        clear(self.screen)

    def _queue_ui_action(self, action, *args):
        self._pending_ui_action = (action, args)

    def _frame(self, heading, show_back=True, back_position=(0.62, 0.40)):
        self._clear_screen()
        self._emblems = []
        c = self.screen
        panel(c, 0, 0, 1.6, 0.92, fill="bg2", border=self.info["theme"]["primary"], alpha=0.93)
        label(c, heading, -0.76, 0.40, 2.0, "cyan", origin=(-0.5, 0))
        label(c, f"{self.info['number']:02d}  {self.info['title']} — {self.info['subtitle']}",
              -0.76, 0.345, 0.8, "muted", origin=(-0.5, 0))
        if show_back:
            button(c, "RETURN TO ARCADE", *back_position, 0.30, 0.05, on_click=self.return_to_arcade,
                   text_scale=0.8, border_color="purple")
        return c

    # ---------------------------------------------------------------- intro
    def _intro_pages(self):
        i = self.info
        lv = "\n".join(f"  Level {n + 1}: {l['name']}" for n, l in enumerate(i["levels"]))
        return [
            ("TITLE", None),
            ("STORYLINE", "\n\n".join(i["story"])),
            ("CHARACTERS", "\n\n".join(f"{n} — {d}" for n, d in i["characters"])),
            ("MISSION BRIEFING", f"{i['objective']}\n\nCAMPAIGN\n{lv}\n\nCategory: {i['category']}"),
            ("CONTROLS & RULES", "CONTROLS\n" + "\n".join(f"  • {x}" for x in i["controls"]) +
             "\n\nRULES\n" + "\n".join(f"  • {x}" for x in i["rules"])),
        ]

    def show_intro_page(self, page):
        self.state = "intro"
        self._page = page
        pages = self._intro_pages()
        c = self._frame(pages[page][0] if page else "TITLE SCREEN",
                        back_position=(0.62, 0.27) if page == 0 else (0.62, 0.40))
        self._apply_mouse()
        if page == 0:
            e = build_emblem(self.game_id, c, 0.28, (-0.38, 0.0, -0.05))
            self._emblems.append(e)
            label(c, self.info["title"], 0.18, 0.12, 3.0, "cyan")
            label(c, self.info["subtitle"], 0.18, 0.03, 1.4, "purple")
            label(c, f"{self.info['category']}  •  {self.info['gameplay']}", 0.18, -0.04, 0.85, "muted")
            label(c, f"Your best: {self.arcade.scores.game_best(self.game_id)} pts", 0.18, -0.10, 0.95, "gold")
        else:
            body = wrap(pages[page][1], 1.45, 0.95)
            self._reveal_full = body
            self._reveal = 0.0
            self._reveal_text = label(c, "", -0.76, 0.28, 0.95, "text", origin=(-0.5, 0.5))
        # navigation
        if page > 0:
            button(c, "< BACK", -0.55, -0.40, 0.22, 0.055,
                   on_click=lambda: self._queue_ui_action(self.show_intro_page, page - 1),
                   fill_alpha=0, border_color=None)
        if page < len(pages) - 1:
            button(c, "NEXT >", 0.0, -0.40, 0.28, 0.055,
                   on_click=lambda: self._queue_ui_action(self.show_intro_page, page + 1),
                   border_color=self.info["theme"]["primary"])
        else:
            button(c, "CONTINUE >", 0.0, -0.40, 0.28, 0.055,
                   on_click=lambda: self._queue_ui_action(self.show_launch_screen),
                   border_color=self.info["theme"]["primary"])
        button(c, "SKIP INTRO", 0.55, -0.40, 0.22, 0.055,
               on_click=lambda: self._queue_ui_action(self.show_launch_screen),
               text_scale=0.8, border_color=self.info["theme"]["primary"])

    def show_launch_screen(self):
        """Difficulty + level selection + Start Game."""
        self.state = "intro"
        c = self._frame("START GAME", back_position=(0.62, 0.27))
        prof = self.arcade.profile
        unlocked = prof.unlocked_level(self.game_id)
        label(c, "DIFFICULTY", -0.76, 0.24, 1.0, "muted", origin=(-0.5, 0))
        self._diff_label = label(c, DIFFICULTIES[self.difficulty].upper(), -0.3, 0.24, 1.2, "gold")
        button(c, "CHANGE", -0.05, 0.24, 0.18, 0.05, on_click=self._cycle_difficulty, text_scale=0.8)
        label(c, self._difficulty_hint(), -0.76, 0.17, 0.8, "muted", origin=(-0.5, 0), wrap_width=1.4)
        label(c, "SELECT LEVEL", -0.76, 0.06, 1.0, "muted", origin=(-0.5, 0))
        for n in range(1, LEVELS_PER_GAME + 1):
            x = -0.58 + (n - 1) * 0.29
            lv = self.info["levels"][n - 1]
            ok = n <= unlocked
            done = prof.is_level_completed(self.game_id, n)
            tag = "DONE" if done else ("OPEN" if ok else "LOCKED")
            panel(c, x, -0.10, 0.27, 0.27, fill="panel_hi" if ok else "bg", border="good" if done
                  else ("cyan" if ok else "muted"), alpha=0.9)
            label(c, f"LEVEL {n}", x, -0.01, 0.9, "gold" if ok else "muted")
            label(c, lv["name"], x, -0.06, 0.65, "text" if ok else "muted", wrap_width=0.24)
            label(c, f"{tag}  best {self.arcade.scores.level_best(self.game_id, n)}", x, -0.19, 0.6, "muted")
            if ok:
                button(c, "PLAY", x, -0.25, 0.14, 0.04,
                       on_click=lambda k=n: self._queue_ui_action(self.start_level, k),
                       text_scale=0.75)
        button(c, "START GAME", 0.0, -0.40, 0.34, 0.06,
               on_click=lambda: self._queue_ui_action(
                   self.start_level, min(unlocked, LEVELS_PER_GAME)), border_color="good")
        button(c, "< STORY", -0.55, -0.40, 0.22, 0.055,
               on_click=lambda: self._queue_ui_action(
                   self.show_intro_page, len(self._intro_pages()) - 1), text_scale=0.8)

    def _difficulty_hint(self):
        return self.info.get("difficulty_notes", "Higher difficulty changes timers, speed, counts and subtlety.")

    def _cycle_difficulty(self):
        self.difficulty = (self.difficulty + 1) % 3
        self.arcade.profile.set_difficulty(self.game_id, self.difficulty)
        self._diff_label.text = DIFFICULTIES[self.difficulty].upper()
        self.sound("click")

    # ---------------------------------------------------------------- briefing
    def start_level(self, level):
        self.level = level
        self.state = "brief"
        c = self._frame(f"MISSION {level}: {self.level_info['name'].upper()}")
        label(c, wrap(self.level_info["brief"], 1.4, 1.0), -0.76, 0.26, 1.0, "text", origin=(-0.5, 0.5))
        label(c, f"Difficulty: {DIFFICULTIES[self.difficulty]}   |   Target time: "
                 f"{format_time(self.level_info['target_time'])}", -0.76, -0.22, 0.9, "gold", origin=(-0.5, 0))
        label(c, "Why it matters: " + wrap(self.level_info["edu"], 1.4, 0.8), -0.76, -0.28, 0.8, "muted",
              origin=(-0.5, 0.5))
        button(c, "BEGIN MISSION", 0.0, -0.40, 0.34, 0.06,
               on_click=lambda: self._queue_ui_action(self.begin_level), border_color="good")
        button(c, "< LEVELS", -0.55, -0.40, 0.22, 0.055,
               on_click=lambda: self._queue_ui_action(self.show_launch_screen), text_scale=0.8)

    def begin_level(self):
        self._clear_screen()
        self._clear_world()
        self.level_score = 0
        self.level_correct = self.level_incorrect = self.level_hints = 0
        self.time_used = 0.0
        self.paused = False
        self.reset_camera()
        self.setup_environment(self.info["theme"]["bg"])
        self.fx = FxSystem(self.root, self.settings)
        self.build_level(self.level)
        self._build_hud()
        self.state = "playing"
        self._apply_mouse()

    def _clear_world(self):
        for c in list(self.root.children):
            destroy(c)
        self.fx.items = []
        for p in self._popups:
            destroy(p[0])
        self._popups = []
        self.teardown_level()

    # --------------------------------------------------------------------- HUD
    def _build_hud(self):
        h = self.hud
        c = self.screen
        panel(c, 0, 0.46, 1.78, 0.075, fill="bg", border="cyan", alpha=0.75, bw=0.002)
        button(c, "MENU", -0.76, 0.46, 0.16, 0.05, on_click=self.return_to_arcade,
               text_scale=0.65, border_color="purple")
        label(c, f"L{self.level}  {self.level_info['name']}", -0.55, 0.46, 0.85, "cyan", origin=(-0.5, 0))
        h["score"] = label(c, "SCORE 0", 0.0, 0.46, 1.2, "gold")
        h["time"] = label(c, "00:00", 0.80, 0.46, 1.0, "text", origin=(0.5, 0))
        h["status"] = label(c, "", -0.86, 0.405, 0.85, "text", origin=(-0.5, 0))
        h["msg_frame"] = Entity(parent=c)
        h["msg_bg"] = panel(h["msg_frame"], 0, -0.42, 1.5, 0.12, fill="bg2", border="cyan", alpha=0.9)
        h["msg_who"] = label(h["msg_frame"], "", -0.72, -0.37, 0.8, "cyan", origin=(-0.5, 0))
        h["msg"] = label(h["msg_frame"], "", -0.72, -0.395, 0.85, "text", origin=(-0.5, 0.5))
        h["msg_frame"].enabled = False
        self._last_hud = (None, None)

    def set_status(self, text, color_name="text"):
        if self.hud.get("status") is not None:
            self.hud["status"].text = text
            self.hud["status"].color = col(color_name)

    def say(self, text, kind="info", who="", seconds=7.0):
        """Educational feedback / guide dialogue shown at the bottom of the HUD."""
        h = self.hud
        if not h.get("msg"):
            return
        colors = {"good": "good", "bad": "danger", "info": "text", "hint": "gold"}
        h["msg_frame"].enabled = True
        h["msg_who"].text = who.upper()
        h["msg"].text = wrap(text, 1.42, 0.85)
        h["msg"].color = col(colors.get(kind, "text"))
        self.msg_timer = seconds

    def popup(self, text, color_name="gold", x=0.0, y=0.1):
        t = label(self.screen, text, x, y, 1.6, color_name)
        self._popups.append([t, 1.1])

    # ----------------------------------------------------------------- scoring
    def award(self, points, correct=True, say=None, who=""):
        self.level_score += int(points)
        if correct:
            self.level_correct += 1
        if points:
            self.popup(f"+{int(points)}", "good", 0.0, 0.12)
        self.sound("correct")
        if say:
            self.say(say, "good", who)

    def penalize(self, points, say=None, who="", wrong=True):
        before = self.level_score
        self.level_score = max(0, self.level_score - int(points))
        if wrong:
            self.level_incorrect += 1
        if before != self.level_score:
            self.popup(f"-{before - self.level_score}", "danger", 0.0, 0.12)
        self.sound("wrong")
        if say:
            self.say(say, "bad", who)

    def use_hint(self, cost, text, who="HINT"):
        self.level_hints += 1
        before = self.level_score
        self.level_score = max(0, self.level_score - int(cost))
        if before != self.level_score:
            self.popup(f"-{before - self.level_score}", "danger", 0.0, 0.12)
        self.sound("click")
        self.say(text, "hint", who, 9.0)

    def bonus(self, points, label_text):
        self.level_score += int(points)
        self.popup(f"{label_text} +{int(points)}", "gold", 0.0, 0.2)
        self.sound("unlock")

    # ------------------------------------------------------------------ results
    def _accuracy(self):
        total = self.level_correct + self.level_incorrect
        return 100.0 if total == 0 else 100.0 * self.level_correct / total

    def complete_level(self, lesson="", bonus=0):
        if self.state != "playing":
            return
        if bonus:
            self.bonus(bonus, "BONUS")
        self.state = "results"
        self.paused = False
        self._apply_mouse()
        a = self.arcade
        game_done = a.profile.complete_level(self.game_id, self.level)
        improved = a.scores.record_level(self.game_id, self.level, self.level_score)
        a.profile.add_stats(self.game_id, self.level_correct, self.level_incorrect,
                            self.level_hints, self.time_used)
        new_ach = a.achievements.evaluate_level_result(
            a.profile, self.game_id, self.level, self.level_correct, self.level_incorrect,
            self.time_used, self.level_info["target_time"], True)
        for aid in new_ach:
            self._toast_achievement(aid)
        self.sound("levelup")
        self._show_results(True, lesson, new_ach, improved, game_done)

    def fail_level(self, reason, lesson=""):
        if self.state != "playing":
            return
        self.state = "gameover"
        self._apply_mouse()
        a = self.arcade
        a.profile.add_stats(self.game_id, self.level_correct, self.level_incorrect,
                            self.level_hints, self.time_used)
        self.sound("gameover")
        self._show_results(False, lesson, [], False, False, reason)

    def _show_results(self, success, lesson, new_ach, improved, game_done, reason=""):
        self._clear_screen()
        self._hud_reset()
        c = self._frame("MISSION COMPLETE" if success else "GAME OVER", show_back=False)
        col_x = -0.76
        a = self.arcade
        if not success:
            label(c, wrap(reason, 1.4, 1.0), col_x, 0.28, 1.0, "danger", origin=(-0.5, 0.5))
        self._improved = improved
        rows = self.result_rows(success)
        y = 0.20 if success else 0.10
        for k, v in rows:
            label(c, k, col_x, y, 0.85, "muted", origin=(-0.5, 0))
            label(c, v, -0.10, y, 0.95, "text", origin=(-0.5, 0))
            y -= 0.048
        ach_txt = ", ".join(self.arcade.achievement_title(i) for i in new_ach) or "none this mission"
        label(c, "ACHIEVEMENTS EARNED", col_x, y, 0.85, "muted", origin=(-0.5, 0))
        label(c, ach_txt, -0.10, y, 0.95, "gold", origin=(-0.5, 0))
        edu = lesson or self.level_info["edu"]
        label(c, "WHAT YOU LEARNED", 0.30, 0.20 if success else 0.10, 0.9, "cyan", origin=(-0.5, 0))
        label(c, wrap(edu, 0.46, 0.8), 0.30, 0.16 if success else 0.06, 0.8, "text", origin=(-0.5, 0.5))
        if success and self.level == LEVELS_PER_GAME:
            label(c, wrap(self.info["ending"], 1.4, 0.9), col_x, -0.27, 0.9, "good", origin=(-0.5, 0.5))
        if success and self.level < LEVELS_PER_GAME:
            button(c, "NEXT LEVEL", 0.15, -0.40, 0.26, 0.055,
                   on_click=lambda: self._queue_ui_action(self.start_level, self.level + 1),
                   border_color="good")
        button(c, "REPLAY", -0.17, -0.40, 0.22, 0.055,
               on_click=lambda: self._queue_ui_action(self.start_level, self.level))
        button(c, "LEVEL SELECT", -0.45, -0.40, 0.24, 0.055,
               on_click=lambda: self._queue_ui_action(self.show_launch_screen), text_scale=0.8)
        button(c, "RETURN TO ARCADE", 0.55, -0.40, 0.32, 0.055, on_click=self.return_to_arcade,
               border_color="purple")

    def _hud_reset(self):
        self.hud = {}
        self.msg_timer = 0

    def _toast_achievement(self, ach_id):
        self.arcade.toasts.push("ACHIEVEMENT UNLOCKED", self.arcade.achievement_title(ach_id), "gold")
        self.sound("unlock")

    # ------------------------------------------------------------------- pause
    def pause(self):
        if self.state != "playing" or self.paused:
            return
        self.paused = True
        self._apply_mouse()
        self._build_pause_menu()
        self.on_pause()

    def resume(self):
        if not self.paused:
            return
        self._close_pause()
        self.paused = False
        self._apply_mouse()
        self.on_resume()

    def _close_pause(self):
        if self._settings_screen:
            self._settings_screen.destroy()
            self._settings_screen = None
        if self._pause_entity:
            destroy(self._pause_entity)
            self._pause_entity = None

    def _build_pause_menu(self):
        self._close_pause()
        e = Entity(parent=self.ui, position=Vec3(0, 0, -0.4))
        self._pause_entity = e
        Entity(parent=e, model="quad", scale=(4, 4), position=Vec3(0, 0, 0.1), color=col("#000000", 0.55))
        panel(e, 0, 0, 0.7, 0.62, fill="bg2", border="purple", alpha=0.97)
        label(e, "PAUSED", 0, 0.22, 2.2, "cyan")
        button(e, "RESUME", 0, 0.10, 0.4, 0.07,
               on_click=lambda: self._queue_ui_action(self.resume), border_color="good")
        button(e, "RESTART LEVEL", 0, 0.00, 0.4, 0.07,
               on_click=lambda: self._queue_ui_action(self._restart))
        button(e, "SETTINGS", 0, -0.10, 0.4, 0.07, on_click=self._open_pause_settings)
        button(e, "RETURN TO IT ARCADE", 0, -0.20, 0.4, 0.07, on_click=self.return_to_arcade,
               border_color="purple")

    def _open_pause_settings(self):
        if self._pause_entity:
            self._pause_entity.enabled = False
        self._settings_screen = SettingsScreen(self.ui, self.arcade, self._settings_closed)

    def _settings_closed(self):
        self._settings_screen = None
        if self._pause_entity:
            self._pause_entity.enabled = True

    def _restart(self):
        self._close_pause()
        self.paused = False
        self.begin_level()

    # ------------------------------------------------------------- engine loop
    def _apply_mouse(self):
        lock = self.MOUSE_LOCK and self.state == "playing" and not self.paused
        try:
            mouse.locked = lock
            mouse.visible = not lock
        except Exception:
            pass

    def update(self):
        if self.state == "closed":
            return
        if self._pending_ui_action is not None:
            action, args = self._pending_ui_action
            self._pending_ui_action = None
            action(*args)
            return
        dt = utime.dt
        for e in self._emblems:
            e.rotation_y += 45 * dt
        if self._reveal_text is not None and self._reveal < len(self._reveal_full):
            self._reveal = min(len(self._reveal_full), self._reveal + dt * 140)
            self._reveal_text.text = self._reveal_full[:int(self._reveal)]
        for p in list(self._popups):
            p[1] -= dt
            p[0].y += dt * 0.08
            if p[1] <= 0:
                destroy(p[0])
                self._popups.remove(p)
        if self.state == "playing" and not self.paused:
            self.time_used += dt
            if self.msg_timer > 0:
                self.msg_timer -= dt
                if self.msg_timer <= 0 and self.hud.get("msg"):
                    self.hud["msg"].text = ""
                    self.hud["msg_who"].text = ""
                    self.hud["msg_frame"].enabled = False
            self.tick(dt)
            if self.state != "playing":
                return
            self.fx.update(dt)
            self._update_hud()

    def _update_hud(self):
        h = self.hud
        if not h.get("score"):
            return
        key = (self.level_score, int(self.time_used))
        if key != self._last_hud:
            h["score"].text = f"SCORE {self.level_score}"
            h["time"].text = format_time(self.time_used)
            self._last_hud = key

    def input(self, key):
        if self.state == "closed":
            return
        if key == "escape":
            if self.state == "playing":
                (self.resume if self.paused else self.pause)()
            elif self.state in ("intro", "brief", "results", "gameover") and not self._settings_screen:
                self.return_to_arcade()
            return
        if self.state == "playing" and not self.paused:
            self.handle_key(key)

    # ----------------------------------------------------------------- shutdown
    def return_to_arcade(self):
        self.arcade.request_menu()

    def shutdown(self):
        """Destroy everything this game created and restore global engine state."""
        if self.state == "closed":
            return
        self.state = "closed"
        try:
            mouse.locked = False
            mouse.visible = True
        except Exception:
            pass
        self.teardown_level()
        self._close_pause()
        self.fx.clear()
        destroy(self.ui)
        destroy(self.root)
        self.reset_camera()
        try:
            scene.fog_density = 0
        except Exception:
            pass
        destroy(self)

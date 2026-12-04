"""GAME 07 - JAVA DEBUGGER: fix buggy Java programs in a code editor and run them."""
import re

from ursina import Button, Entity, Vec3, camera, destroy, mouse

from config import MONO_FONT
from core.game_base import BaseGame
from core.text_capture import TextCapture
from core.ui_manager import button, clear, col, label, panel, wrap
from games.java_debugger import story
from games.java_debugger.challenges import challenges_for
from games.java_debugger.code_editor import CodeView, EditorBuffer
from games.java_debugger.debugger import JavaRunner
from games.java_debugger.environment import Lab

WHO = "COMPILER BOT"
POINTS = (100, 75, 50)
HINTED_POINTS = 25
NO_HINT_BONUS = 100
GIVE_UP_AFTER = (3, 3, 5)
BUG_LINE = re.compile(r"Main\.java:(\d+):")


def points_for(attempt_number, hints_used):
    """Points for solving on the given (1-based) attempt."""
    if hints_used:
        return HINTED_POINTS
    return POINTS[min(attempt_number, 3) - 1]


class JavaDebuggerGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.runner = JavaRunner()
        self.capture = TextCapture()
        self.buf = EditorBuffer("")
        self.view = None
        self.lab = None
        self.challenge_ui = None
        self.giveup_container = None

    def build_backdrop(self):
        self.lab = Lab(self.root)
        camera.position = Vec3(0, 4, -6)
        camera.rotation = Vec3(8, 0, 0)

    def build_level(self, level):
        self.lab = Lab(self.root, len(challenges_for(level)))
        camera.position = Vec3(0, 4, -6)
        camera.rotation = Vec3(8, 0, 0)
        self.challenges = challenges_for(level)
        self.idx = 0
        self.fixed = 0
        self.gave_up_any = False
        self.challenge_ui = Entity(parent=self.screen)
        self.say(self.level_info["brief"], "info", WHO, 8.0)
        self._show()

    def teardown_level(self):
        self.capture.stop()

    # ------------------------------------------------------------- challenge
    def _show(self):
        clear(self.challenge_ui)
        ch = self.ch = self.challenges[self.idx]
        self.attempts = 0
        self.hints_here = 0
        self.resolved = False
        self.running = False
        self.error_line = None
        self.buf.set_text(ch["code"])
        self.capture.start(self._on_char)
        panel(self.challenge_ui, 0, 0.32, 1.7, 0.1, fill="bg2", border=self.INFO["theme"]["primary"], alpha=0.88)
        label(self.challenge_ui, f"CHALLENGE {self.idx + 1}/{len(self.challenges)}  {ch['title']}",
              -0.82, 0.325, 0.9, "gold", origin=(-0.5, 0))
        label(self.challenge_ui, wrap("TASK: " + ch["task"], 1.6, 0.75), -0.82, 0.29, 0.75, "text", origin=(-0.5, 0.5))
        panel(self.challenge_ui, -0.27, 0.02, 1.1, 0.46, fill="bg", border="cyan", alpha=0.92)
        panel(self.challenge_ui, 0.58, 0.02, 0.52, 0.46, fill="bg", border="purple", alpha=0.92)
        label(self.challenge_ui, "OUTPUT", 0.34, 0.235, 0.7, "purple", origin=(-0.5, 0))
        invisible = col("#ffffff", 0.0)
        self.code_click = Button(parent=self.challenge_ui, model="quad", position=Vec3(-0.27, 0.02, -0.01),
                                 scale=(1.1, 0.46), color=invisible, highlight_color=invisible,
                                 pressed_color=invisible, collider="box")
        self.code_click.on_click = self._place_cursor
        self.view = CodeView(self.challenge_ui, -0.80, 0.24, scale=0.58, font=MONO_FONT)
        target = ch["expected"].rstrip("\n") or "(no output)"
        guide = f"TARGET OUTPUT:\n{target}\n\nClick code to place cursor, edit it, then press RUN."
        self.out_label = label(self.challenge_ui, wrap(guide, 0.48, 0.6), 0.34, 0.21, 0.6, "text",
                               origin=(-0.5, 0.5))
        self.hint_btn = button(self.challenge_ui, "HINT (F1)", -0.55, -0.27, 0.16, 0.045, on_click=self.hint, text_scale=0.7, border_color="gold")
        button(self.challenge_ui, "RUN (F5)", -0.37, -0.27, 0.16, 0.045, on_click=self.run_code, text_scale=0.7, border_color="good")
        button(self.challenge_ui, "RESET", -0.19, -0.27, 0.16, 0.045, on_click=self.reset_code, text_scale=0.7, border_color="danger")
        self.giveup_btn = None
        self.giveup_container = None
        self.next_btn = None
        self._status()
        self._draw()

    def _status(self):
        self.set_status(f"Challenge {self.idx + 1}/{len(self.challenges)} | runs {self.attempts} | hints {self.hints_here} | "
                        f"{'REAL JAVA' if self.runner.real_execution_allowed() else 'FALLBACK'}", "muted")

    def _draw(self):
        if self.view:
            self.view.render(self.buf, self.error_line)

    def _place_cursor(self):
        if not self.editable() or self.view is None:
            return
        point = self.view.parent.getRelativePoint(
            camera.ui, Vec3(mouse.position[0], mouse.position[1], 0))
        self.view.place_cursor(self.buf, point.x, point.y)
        self._draw()

    def _set_output(self, text, color="text"):
        self.out_label.text = wrap(text, 0.48, 0.6)
        self.out_label.color = __import__("core.ui_manager", fromlist=["col"]).col(color)

    # ------------------------------------------------------------- editing
    def editable(self):
        return self.state == "playing" and not self.paused and not self.resolved and self.ch is not None

    def _on_char(self, c):
        if self.editable():
            self.buf.insert(c)
            self._draw()

    def handle_key(self, key):
        if self.ch is None:
            return
        if key == "f5":
            self.run_code()
        elif key == "f1":
            self.hint()
        elif self.editable() and self.buf.key(key):
            self._draw()

    def reset_code(self):
        if self.editable():
            self.buf.set_text(self.ch["code"])
            self.error_line = None
            self._set_output("Code restored.", "muted")
            self._draw()

    # ------------------------------------------------------------- running
    def run_code(self):
        if not self.editable() or self.running:
            return
        self.running = True
        self._set_output("Compiling and running...", "muted")
        self.runner.submit(self.buf.text, self.ch["expected"], self.ch["need"], self.ch["ban"])

    def tick(self, dt):
        if self.lab:
            self.lab.update(dt)
        res = self.runner.poll() if self.running else None
        if res is not None:
            self.running = False
            self._handle_result(res)

    def _handle_result(self, res):
        if self.ch is None or self.resolved:
            return
        if res.status == "blocked":
            self._set_output(res.message, "danger")
            self.say(res.message, "warn", WHO, 5)
            return
        self.attempts += 1
        self.error_line = None
        if res.passed:
            pts = points_for(self.attempts, self.hints_here)
            self.award(pts, True, "Bug fixed! " + self.ch["explain"], WHO)
            shown = ("Output:\n" + res.stdout) if res.mode == "java" else res.message
            self._set_output("PASSED\n" + shown, "good")
            self.fixed += 1
            self.lab.set_fixed(self.fixed)
            self._resolve()
            return
        self.penalize(0, None, WHO)
        if res.status == "compile_error":
            m = BUG_LINE.search(res.message)
            self.error_line = int(m.group(1)) if m else None
            self._set_output("COMPILE ERROR\n" + res.message, "danger")
        elif res.status == "runtime_error":
            self._set_output("RUNTIME ERROR\n" + (res.stdout and "Output so far:\n" + res.stdout + "\n" or "") + res.message, "danger")
        elif res.status == "timeout":
            self._set_output("TIME LIMIT\n" + res.message, "danger")
        elif res.status == "wrong_output":
            self._set_output("WRONG OUTPUT\nYours:\n" + res.stdout + "\nExpected:\n" + self.ch["expected"], "gold")
        else:
            self._set_output(res.message, "gold")
        self._status()
        self._draw()
        if self.attempts >= GIVE_UP_AFTER[self.difficulty] and self.giveup_btn is None:
            self.giveup_container = Entity(parent=self.challenge_ui)
            self.giveup_btn = button(self.giveup_container, "GIVE UP", -0.01, -0.27, 0.16, 0.045, on_click=self.give_up,
                                     text_scale=0.7, border_color="danger")

    def give_up(self):
        if not self.editable() or self.attempts < GIVE_UP_AFTER[self.difficulty]:
            return
        self.gave_up_any = True
        self.buf.set_text(self.ch["solution"])
        self.error_line = None
        self._draw()
        self.say("Solution shown, no points for this challenge. " + self.ch["explain"], "info", WHO, 8)
        self._set_output("Solution revealed. Study it, then continue.", "muted")
        self._resolve()

    def _resolve(self):
        self.resolved = True
        self.capture.stop()
        if self.giveup_container is not None:
            destroy(self.giveup_container)
            self.giveup_container = None
            self.giveup_btn = None
        last = self.idx >= len(self.challenges) - 1
        self.next_btn = button(self.challenge_ui, "FINISH LEVEL" if last else "NEXT", -0.01, -0.27, 0.18, 0.045,
                               on_click=self._next, text_scale=0.8, border_color="good")
        self.fx.burst(Vec3(self.lab.bugs[min(self.idx, len(self.lab.bugs) - 1)].x, 6, 10), "#34d399", 14, 3.0)

    def _next(self):
        if not self.resolved or self.state != "playing":
            return
        if self.idx >= len(self.challenges) - 1:
            bonus = NO_HINT_BONUS if (self.level_hints == 0 and not self.gave_up_any) else 0
            self.complete_level(lesson=self.level_info["edu"], bonus=bonus)
        else:
            self.idx += 1
            self._show()

    # ---------------------------------------------------------------- hints
    def hint(self):
        if not self.editable():
            return
        hints = self.ch["hints"]
        n = min(self.hints_here, len(hints) - 1)
        text = hints[n]
        if self.difficulty == 2 and n == len(hints) - 1:
            text = hints[n - 1] + " (No more help on Expert.)"
        self.hints_here += 1
        self.use_hint(0, f"Hint {n + 1}/{len(hints)}: {text}", WHO)
        self._status()

"""GAME 05 - PASSWORD MASTER: 3D vault + password, logic, pattern and authentication puzzles."""
import math

from ursina import Entity, Vec3, camera

from core.fx import ball  # noqa: F401
from core.game_base import BaseGame
from core.text_capture import TextCapture
from core.ui_manager import button, clear, col, label, panel, wrap
from games.password_master import story
from games.password_master.puzzle_system import (A_POINTS, HINT_COST, NO_HINT_BONUS, PUZZLE_POINTS, WRONG_PENALTY,
                                                 build_level, check_requirements)
from games.password_master.vault import Vault

MAX_WRONG = (3, 2, 2)
PX = 0.49            # puzzle panel centre x
TITLES = {"A": "PASSWORD STRENGTH", "B": "BUILD A PASSWORD", "C": "LOGIC LOCK", "D": "PATTERN CHAMBER",
          "E": "AUTHENTICATION KNOWLEDGE"}


class PasswordMasterGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.vault = None
        self.capture = TextCapture()
        self.cp = None
        self.ch = None

    def build_backdrop(self):
        self.vault = Vault(self.root)
        camera.position = self.vault.camera_pos(0)
        camera.rotation = Vec3(0, 0, 0)

    def build_level(self, level):
        self.vault = Vault(self.root)
        camera.position = self.vault.camera_pos(level - 1)
        camera.rotation = Vec3(0, 0, 0)
        self.challenges = build_level(level, self.difficulty)
        self.idx = 0
        self.cp = Entity(parent=self.screen)
        self.say(self.level_info["brief"], "info", "KEYMASTER ARIA", 8.0)
        self._show()

    def teardown_level(self):
        self.capture.stop()
        self.ch = None

    # ---------------------------------------------------------------- challenge
    def _show(self):
        clear(self.cp)
        self.capture.stop()
        self.ch = ch = self.challenges[self.idx]
        self.wrong = 0
        self.resolved = False
        self.hints_here = 0
        self.max_wrong = 1 if ch["type"] == "A" else MAX_WRONG[self.difficulty]
        self.entered = ""
        self.set_status(f"Challenge {self.idx + 1}/{len(self.challenges)}", "muted")
        panel(self.cp, PX, 0.015, 0.76, 0.68, fill="bg2", border=self.INFO["theme"]["primary"], alpha=0.86)
        label(self.cp, f"{TITLES[ch['type']]}   ({self.idx + 1}/{len(self.challenges)})", 0.14, 0.30, 0.95, "gold",
              origin=(-0.5, 0))
        self.state_lab = label(self.cp, "", 0.86, 0.30, 0.8, "muted", origin=(0.5, 0))
        self.hint_btn = button(self.cp, f"HINT  (-{HINT_COST})", 0.23, -0.285, 0.2, 0.045, on_click=self.hint,
                               text_scale=0.75, border_color="gold")
        self.next_btn = None
        getattr(self, "_build_" + ch["type"])(ch)

    def _attempts_text(self):
        left = self.max_wrong - self.wrong
        return f"tries left: {left}" if self.max_wrong > 1 else ""

    def _build_A(self, ch):
        label(self.cp, "How strong is this (fictional) password?", PX, 0.2, 0.95, "text")
        label(self.cp, ch["password"], PX, 0.07, 2.0, "cyan")
        for k, name in enumerate(("Weak", "Moderate", "Strong")):
            button(self.cp, name.upper(), 0.23 + k * 0.26, -0.1, 0.23, 0.07,
                   on_click=lambda n=name: self._submit(n == ch["answer"]),
                   border_color=("danger", "gold", "good")[k])

    def _build_B(self, ch):
        self.capture.start(self._on_char)
        label(self.cp, "Create a password that satisfies every rule. (Fictional puzzle only: never type a real password!)",
              0.14, 0.235, 0.62, "muted", origin=(-0.5, 0))
        self.pw_label = label(self.cp, "_", 0.14, 0.17, 1.4, "cyan", origin=(-0.5, 0))
        self.req_label = label(self.cp, "", 0.14, 0.12, 0.8, "text", origin=(-0.5, 0.5))
        self.submit_btn, self.submit_label = button(
            self.cp, "SUBMIT", 0.77, -0.285, 0.17, 0.05, on_click=self._submit_pw, border_color="good")
        self._refresh_B()

    def _refresh_B(self):
        self.pw_label.text = (self.entered or "") + "_"
        rows = check_requirements(self.entered, self.ch["req"])
        self.req_label.text = "\n".join(("[x] " if ok else "[ ] ") + t for t, ok in rows)

    def _on_char(self, c):
        if self.ch and self.ch["type"] == "B" and not self.resolved and self.state == "playing" and not self.paused:
            if len(self.entered) < 32:
                self.entered += c
                self._refresh_B()

    def _submit_pw(self):
        if self.resolved:
            return
        rows = check_requirements(self.entered, self.ch["req"])
        self._submit(all(ok for _, ok in rows),
                     wrong_text="Not yet: " + "; ".join(t for t, ok in rows if not ok) if not all(ok for _, ok in rows) else "")

    def _build_C(self, ch):
        label(self.cp, "\n".join("- " + c for c in ch["clues"]), 0.14, 0.255, 0.75, "text", origin=(-0.5, 0.5))
        self.code_label = label(self.cp, "", 0.86, 0.255, 1.3, "cyan", origin=(0.5, 0))
        self._refresh_C()
        for d in range(10):
            button(self.cp, str(d), PX - 0.23 + (d % 5) * 0.115, -0.11 - (d // 5) * 0.085, 0.1, 0.07,
                   on_click=lambda x=d: self._digit(x), text_scale=1.2)
        self.clear_btn, _ = button(self.cp, "CLEAR", 0.42, -0.285, 0.15, 0.05,
                                   on_click=self._clear_code, border_color="danger", text_scale=0.8)
        self.enter_btn, self.enter_label = button(self.cp, "ENTER", 0.60, -0.285, 0.15, 0.05,
                                                  on_click=self._submit_code, border_color="good", text_scale=0.8)

    def _refresh_C(self):
        n = self.ch["length"]
        self.code_label.text = " ".join(list(self.entered) + ["_"] * (n - len(self.entered)))

    def _digit(self, d):
        if self.resolved or len(self.entered) >= self.ch["length"]:
            return
        self.entered += str(d)
        self._refresh_C()
        self.sound("click")

    def _clear_code(self):
        if not self.resolved:
            self.entered = ""
            self._refresh_C()

    def _submit_code(self):
        if self.resolved or len(self.entered) != self.ch["length"]:
            return
        ok = tuple(int(c) for c in self.entered) == self.ch["code"]
        self._submit(ok)
        if not ok and not self.resolved:
            self.entered = ""
            self._refresh_C()

    def _build_D(self, ch):
        label(self.cp, "Find the missing element.", PX, 0.2, 0.95, "text")
        label(self.cp, "   ".join(ch["shown"]), PX, 0.08, 2.0, "cyan")
        for k, opt in enumerate(ch["options"]):
            button(self.cp, opt, 0.23 + k * 0.175, -0.1, 0.15, 0.08,
                   on_click=lambda o=opt: self._submit(o == ch["answer"]), text_scale=1.2, border_color="cyan")

    def _build_E(self, ch):
        label(self.cp, wrap(ch["question"], 0.70, 0.95), PX, 0.2, 0.95, "text")
        for k, (text, ok) in enumerate(ch["options"]):
            shown = wrap(text, 0.66, 0.8)
            button(self.cp, shown, PX, 0.06 - k * 0.09, 0.70, 0.07, on_click=lambda o=ok: self._submit(o),
                   text_scale=0.8, border_color="purple")

    # ------------------------------------------------------------- resolution
    def _submit(self, correct, wrong_text=""):
        if self.resolved or self.state != "playing":
            return
        ch = self.ch
        pts = A_POINTS if ch["type"] == "A" else PUZZLE_POINTS
        if correct:
            self.award(pts, True, "Correct! " + ch["explain"], "KEYMASTER ARIA")
            self._resolve()
            return
        self.wrong += 1
        if self.wrong >= self.max_wrong:
            self.penalize(WRONG_PENALTY if ch["type"] != "A" else 0, "The answer was revealed. " + self._answer_text(ch) +
                          " " + ch["explain"], "KEYMASTER ARIA")
            self._resolve()
        else:
            self.penalize(WRONG_PENALTY, (wrong_text + " " if wrong_text else "") + "Not correct. Try again.",
                          "KEYMASTER ARIA")
            self.state_lab.text = self._attempts_text()

    def _answer_text(self, ch):
        t = ch["type"]
        if t == "A":
            return f"Answer: {ch['answer']}."
        if t == "B":
            return "Use 14+ mixed characters with no common words."
        if t == "C":
            return "Code: " + "".join(map(str, ch["code"])) + "."
        if t == "D":
            return f"Answer: {ch['answer']}."
        return "Correct option: " + next(o for o, ok in ch["options"] if ok) + "."

    def _resolve(self):
        self.resolved = True
        self.capture.stop()
        self.vault.chambers[self.level - 1].set_progress(self.idx + 1, len(self.challenges))
        self.fx.burst(Vec3(self.vault.chambers[self.level - 1].x0, 4, 14), "#fbbf24", 14, 3.0)
        last = self.idx >= len(self.challenges) - 1
        next_text = "FINISH LEVEL" if last else "NEXT"
        if self.ch["type"] == "B":
            self.submit_btn.on_click = self._next
            self.submit_label.text = next_text
            self.next_btn = self.submit_btn
        elif self.ch["type"] == "C":
            self.enter_btn.on_click = self._next
            self.enter_label.text = next_text
            self.next_btn = self.enter_btn
        else:
            self.next_btn = button(self.cp, next_text, 0.77, -0.30, 0.17, 0.05,
                                   on_click=self._next, border_color="good")

    def _next(self):
        if not self.resolved or self.state != "playing":
            return
        if self.idx >= len(self.challenges) - 1:
            self.vault.chambers[self.level - 1].door_target = 1.0
            bonus = NO_HINT_BONUS if self.level_hints == 0 else 0
            self.complete_level(lesson=self.level_info["edu"], bonus=bonus)
        else:
            self.idx += 1
            self._show()

    # ------------------------------------------------------------------- hints
    def hint(self):
        if self.state != "playing" or self.paused or self.resolved or self.ch is None:
            return
        ch, t = self.ch, self.ch["type"]
        if t == "A":
            text = "Count the length and character types, then ask: is it a common word or an easy sequence?"
        elif t == "B":
            bad = [x for x, ok in check_requirements(self.entered, ch["req"]) if not ok]
            text = ("Still missing: " + bad[0]) if bad else "Every rule is met. Press SUBMIT."
        elif t == "C":
            k = min(self.hints_here, ch["length"] - 1)
            text = f"Digit {k + 1} of the code is {ch['code'][k]}."
        elif t == "D":
            text = ch["hint"]
        else:
            wrong = next(o for o, ok in ch["options"] if not ok)
            text = f"It is NOT: {wrong}"
        self.hints_here += 1
        self.use_hint(HINT_COST, text, "KEYMASTER ARIA")

    def handle_key(self, key):
        if self.ch is None or self.resolved:
            return
        if self.ch["type"] == "B":
            if key == "backspace" and self.entered:
                self.entered = self.entered[:-1]
                self._refresh_B()
            elif key == "enter":
                self._submit_pw()
        elif self.ch["type"] == "C":
            if key == "backspace":
                self.entered = self.entered[:-1]
                self._refresh_C()
            elif key == "enter":
                self._submit_code()
            elif len(key) == 1 and key.isdigit():
                self._digit(int(key))

    def tick(self, dt):
        self.vault.update(dt)
        camera.x = self.vault.camera_pos(self.level - 1).x + math.sin(self.time_used * 0.3) * 0.5

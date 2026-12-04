"""GAME 02 - PHISHING DETECTIVE: 3D investigation + decision making."""
import math

from ursina import Vec3, camera

from core.game_base import BaseGame
from games.phishing_detective import story
from games.phishing_detective.detective import DetectiveByte
from games.phishing_detective.email_system import CLUE, CORRECT, PERFECT_ROUND, WRONG, HINT, LevelSession
from games.phishing_detective.environment import Headquarters
from games.phishing_detective.scenarios import REPORT
from games.phishing_detective.ui import EmailPanel


class PhishingDetectiveGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.hq = self.panel = self.session = self.round = None
        self.in_report = False
        self.report_done = False

    # ------------------------------------------------------------------ setup
    def build_backdrop(self):
        self.hq = Headquarters(self.root)
        DetectiveByte(self.root)
        camera.position = Vec3(0, 4.5, -6)
        camera.rotation = Vec3(8, 0, 0)

    def build_level(self, level):
        self.hq = Headquarters(self.root)
        DetectiveByte(self.root)
        camera.position = Vec3(0, 4.5, -6)
        camera.rotation = Vec3(8, 0, 0)
        self.session = LevelSession(level, self.difficulty)
        self.in_report = False
        self.report_done = False
        self.pins = 0
        self.panel = EmailPanel(self.screen, self.on_inspect, self.on_classify, self.on_hint, self.on_next)
        self._start_round()
        self.say(self.level_info["brief"], "info", "AGENT LEXI", 8.0)

    def teardown_level(self):
        self.round = None
        self.panel = None

    # ------------------------------------------------------------------ rounds
    def _start_round(self):
        self.round = self.session.new_round()
        self.panel.show(self.round, self.session.index + 1, len(self.session.emails), self.pins)
        self.hq.set_envelope_state("neutral")
        self._status()

    def _status(self):
        s = self.session
        self.set_status(f"Email {min(s.index + 1, len(s.emails))}/{len(s.emails)}   "
                        f"Correct {sum(s.results)}/{len(s.results)}", "muted")

    def on_inspect(self, key):
        rnd = self.round
        if rnd is None or self.in_report:
            return
        res = rnd.inspect(key)
        self.panel.set_inspector(res["text"], res["kind"])
        self.sound("click")
        if res["kind"] == "clue" and not rnd.done:
            self.panel.mark(key)
            self.panel.update_clues(rnd)
            if res["points"]:
                self.pins = min(8, self.pins + 1)
                self.hq.light_pins(self.pins)
                self.award(res["points"], True)
                self.popup("CLUE FOUND", "danger", -0.1, 0.2)

    def on_hint(self):
        rnd = self.round
        if rnd is None or rnd.done or self.in_report:
            return
        self.use_hint(HINT, rnd.hint(), "AGENT LEXI")

    def on_classify(self, says_phishing):
        rnd = self.round
        if rnd is None or rnd.done or self.in_report:
            return
        res = rnd.classify(says_phishing)
        if res["correct"]:
            self.award(CORRECT, True, story.LEXI_LINES["correct_phish" if rnd.email["phish"] else "correct_legit"],
                       "AGENT LEXI")
            self.hq.set_envelope_state("safe" if not rnd.email["phish"] else "threat")
        else:
            self.penalize(WRONG, story.LEXI_LINES["wrong"], "AGENT LEXI")
            self.hq.set_envelope_state("threat")
        self.fx.burst(Vec3(0, 3, 6), "#34d399" if res["correct"] else "#ff4d5e", 18, 3)
        self.session.record(res["correct"])
        self.panel.show_verdict(rnd, res, self.session.finished)
        self._status()

    def on_next(self):
        if not self.session.finished:
            self._start_round()
        elif self.level == 5 and not self.report_done:
            self._open_report()
        else:
            self._conclude()

    # ------------------------------------------------------------------ report
    def _open_report(self):
        self.in_report = True
        self.round = None
        self.panel.show_report(REPORT["question"], REPORT["options"], self.on_report_pick)
        self.say("AGENT LEXI: study the evidence board behind you, then submit your report.", "info", "AGENT LEXI")

    def on_report_pick(self, idx):
        if self.report_done:
            return
        self.report_done = True
        if REPORT["options"][idx][1]:
            self.award(CORRECT, True, REPORT["explain"], "AGENT LEXI")
        else:
            self.penalize(WRONG, "Not quite. " + REPORT["explain"], "AGENT LEXI")
        self._conclude()

    def _conclude(self):
        s = self.session
        if not s.passed:
            self.fail_level("Investigation failed: fewer than 60% of the emails were classified correctly.",
                            "Review the clues: sender domain, link destination, attachment type, and unusual "
                            "requests. Then try again.")
            return
        lesson = self.level_info["edu"]
        if self.level == 5:
            lesson = REPORT["explain"] + " " + lesson
        self.complete_level(lesson=lesson, bonus=PERFECT_ROUND if s.perfect else 0)

    # -------------------------------------------------------------------- loop
    def tick(self, dt):
        self.hq.update(dt)
        camera.x = math.sin(self.time_used * 0.25) * 1.2
        rnd = self.round
        if rnd is not None and not rnd.done and self.panel is not None:
            self.panel.set_timer(rnd.time_left)
            if rnd.tick(dt):
                self.on_classify(None)

    def handle_key(self, key):
        if key == "tab" and self.panel is not None:
            self.panel.root.enabled = not self.panel.root.enabled

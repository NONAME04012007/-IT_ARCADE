"""Email viewer UI: clickable email parts (the 'magnifying glass') + verdict controls."""
from ursina import Entity

from core.ui_manager import button, clear, col, label, panel, wrap

LEFT_X, LEFT_W = -0.21, 0.98
RIGHT_X, RIGHT_W = 0.58, 0.56
TEXT_W = 0.80


class EmailPanel:
    def __init__(self, container, on_inspect, on_classify, on_hint, on_next):
        self.on_inspect, self.on_classify, self.on_hint, self.on_next = on_inspect, on_classify, on_hint, on_next
        self.root = Entity(parent=container)
        self.rows = {}           # field key -> label entity
        self.base_text = {}
        self.inspector = None
        self.clue_label = None
        self.timer_label = None
        self.action_root = None

    def clear(self):
        clear(self.root)
        self.rows = {}

    def show(self, rnd, index, total, evidence_found):
        self.clear()
        r = self.root
        panel(r, LEFT_X, 0.015, LEFT_W, 0.70, fill="bg2", border="danger", alpha=0.80)
        label(r, f"INBOX  -  EMAIL {index} OF {total}", -0.69, 0.335, 0.9, "cyan", origin=(-0.5, 0))
        y = 0.285
        for key, lab, text in rnd.rows():
            shown = wrap(text, TEXT_W - 0.04, 0.8)
            lines = shown.count("\n") + 1
            h = 0.045 + 0.027 * (lines - 1)
            if lab:
                label(r, lab, -0.69, y - h / 2, 0.65, "muted", origin=(-0.5, 0))
            b, t = button(r, shown, -0.155 + 0.02, y - h / 2, TEXT_W - 0.04, h,
                          on_click=lambda k=key: self.on_inspect(k), border_color="blue", text_scale=0.8)
            self.rows[key] = t
            self.base_text[key] = shown
            y -= h + 0.012
        if rnd.email["link"] and "link" in self.rows:
            label(r, "(click LINK to check where it really goes)", -0.69, y - 0.005, 0.6, "muted", origin=(-0.5, 0))
        for key in rnd.found:
            self.mark(key)
        # right: inspector + actions
        panel(r, RIGHT_X, 0.015, RIGHT_W, 0.70, fill="bg2", border="cyan", alpha=0.80)
        label(r, "MAGNIFYING GLASS", 0.32, 0.335, 0.9, "cyan", origin=(-0.5, 0))
        self.timer_label = label(r, "", 0.84, 0.335, 0.9, "gold", origin=(0.5, 0))
        self.inspector = label(r, "Click any part of the email to examine it.", 0.32, 0.29, 0.78, "text",
                               origin=(-0.5, 0.5))
        self.clue_label = label(r, "", 0.32, -0.065, 0.8, "gold", origin=(-0.5, 0))
        self.update_clues(rnd)
        label(r, f"Evidence pins on the board: {evidence_found}", 0.32, -0.095, 0.7, "muted", origin=(-0.5, 0))
        self.action_root = Entity(parent=r)
        self._actions(rnd)

    def _actions(self, rnd):
        a = self.action_root
        clear(a)
        button(a, "LEGITIMATE", RIGHT_X, -0.16, 0.46, 0.058, on_click=lambda: self.on_classify(False),
               border_color="good")
        button(a, "PHISHING", RIGHT_X, -0.23, 0.46, 0.058, on_click=lambda: self.on_classify(True),
               border_color="danger")
        button(a, "HINT  (-10)", RIGHT_X, -0.295, 0.30, 0.04, on_click=self.on_hint, text_scale=0.7,
               border_color="gold")

    def mark(self, key):
        t = self.rows.get(key)
        if t is not None:
            t.text = "[!] " + self.base_text[key]
            t.color = col("danger")

    def set_inspector(self, text, kind):
        self.inspector.text = wrap(text, RIGHT_W - 0.05, 0.78)
        self.inspector.color = col("danger" if kind == "clue" else "text")

    def update_clues(self, rnd):
        total = len(rnd.email["clues"]) if rnd.email["phish"] else None
        found = len(rnd.found)
        self.clue_label.text = f"Suspicious clues found: {found}" if total is None or rnd.difficulty == 2 \
            else f"Suspicious clues found: {found}"

    def set_timer(self, seconds):
        if self.timer_label is not None:
            self.timer_label.text = "" if seconds is None else f"TIME {int(seconds):02d}s"

    def show_verdict(self, rnd, result, last):
        for key in rnd.revealed:
            self.mark(key)
        clear(self.action_root)
        a = self.action_root
        head = "TIME'S UP" if result["timed_out"] else ("CORRECT" if result["correct"] else "INCORRECT")
        label(a, head, 0.32, -0.14, 1.3, "good" if result["correct"] else "danger", origin=(-0.5, 0))
        verdict = "This email was PHISHING." if rnd.email["phish"] else "This email was LEGITIMATE."
        label(a, wrap(verdict + "  " + result["explanation"], RIGHT_W - 0.05, 0.72), 0.32, -0.17, 0.72, "text",
              origin=(-0.5, 0.5))
        button(a, "FINISH LEVEL" if last else "NEXT EMAIL", RIGHT_X, -0.295, 0.34, 0.05, on_click=self.on_next,
               border_color="good")

    def show_report(self, question, options, on_pick):
        self.clear()
        r = self.root
        panel(r, 0.0, 0.015, 1.5, 0.70, fill="bg2", border="purple", alpha=0.95)
        label(r, "FINAL REPORT  -  OPERATION PHANTOM INBOX", 0, 0.31, 1.3, "cyan")
        label(r, wrap(question, 1.4, 0.95), -0.70, 0.22, 0.95, "text", origin=(-0.5, 0.5))
        y = 0.04
        for i, (text, _ok) in enumerate(options):
            shown = wrap(text, 1.34, 0.85)
            h = 0.06 + 0.027 * shown.count("\n")
            button(r, shown, 0.0, y - h / 2, 1.42, h, on_click=lambda k=i: on_pick(k), text_scale=0.85,
                   border_color="purple")
            y -= h + 0.03

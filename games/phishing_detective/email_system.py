"""Phishing Detective rules: inspection, hints, classification and scoring. Pure Python."""
from games.phishing_detective.scenarios import emails_for_level

CORRECT, CLUE, WRONG, HINT, PERFECT_ROUND = 100, 25, 25, 10, 100
EXPERT_SECONDS = 45
PASS_RATIO = 0.6

FIELD_LABELS = {"sender": "FROM", "subject": "SUBJECT", "p1": "MESSAGE", "p2": "MESSAGE",
                "link": "LINK", "attach": "ATTACHMENT"}


def fields(email, hide_address=False):
    """Ordered (key, label, text) rows the player can inspect."""
    sender = email["name"] if hide_address else f"{email['name']} <{email['addr']}>"
    rows = [("sender", FIELD_LABELS["sender"], sender), ("subject", "SUBJECT", email["subject"])]
    for i, p in enumerate(email["paras"], 1):
        rows.append((f"p{i}", "MESSAGE" if i == 1 else "", p))
    if email["link"]:
        rows.append(("link", "LINK", email["link"][0]))
    if email["attach"]:
        rows.append(("attach", "ATTACHMENT", email["attach"]))
    return rows


class EmailRound:
    """One email being investigated."""

    def __init__(self, email, difficulty=1):
        self.email = email
        self.difficulty = difficulty
        self.hide_address = difficulty == 2
        self.inspected = set()
        self.found = set()
        self.hints_used = 0
        self.done = False
        self.correct = None
        self.time_left = EXPERT_SECONDS if difficulty == 2 else None
        self.revealed = set()
        if difficulty == 0 and email["clues"]:       # Beginner: one clue pre-marked
            first = next(iter(email["clues"]))
            self.found.add(first)
            self.inspected.add(first)
        self.preseeded = set(self.found)

    def rows(self):
        return fields(self.email, self.hide_address and "sender" not in self.inspected)

    def inspect(self, key):
        """Examine one field. Returns dict(kind, text, points, new)."""
        e = self.email
        new = key not in self.inspected
        self.inspected.add(key)
        if key == "sender" and self.hide_address:
            pass
        if key == "link" and e["link"]:
            shown, real = e["link"]
            detail = f"Displayed: {shown}\nReal destination: {real}\n"
        elif key == "sender":
            detail = f"Real address: {e['addr']}\n"
        else:
            detail = ""
        if key in e["clues"]:
            points = CLUE if (new and key not in self.found) else 0
            self.found.add(key)
            return dict(kind="clue", text=detail + "SUSPICIOUS: " + e["clues"][key], points=points, new=new)
        note = e["ok"].get(key, "This detail looks consistent with a normal message.")
        return dict(kind="fine", text=detail + note, points=0, new=new)

    def hint(self):
        """Point at an uninspected clue without giving the answer away."""
        self.hints_used += 1
        pending = [k for k in self.email["clues"] if k not in self.found]
        if pending:
            return f"Look closely at the {FIELD_LABELS.get(pending[0], 'message').lower()}: something does not fit."
        if self.email["phish"]:
            return "You have found the visible clues. Weigh them together."
        return "Check each part. If everything fits normal business, it may be legitimate."

    def tick(self, dt):
        """Expert timer. Returns True when time has run out."""
        if self.time_left is None or self.done:
            return False
        self.time_left = max(0.0, self.time_left - dt)
        return self.time_left <= 0

    def classify(self, says_phishing):
        """Submit a verdict. says_phishing=None means the time ran out."""
        e = self.email
        self.done = True
        correct = says_phishing is not None and bool(says_phishing) == e["phish"]
        self.correct = correct
        missed = [k for k in e["clues"] if k not in self.found]
        self.revealed = set(e["clues"])
        return dict(correct=correct, points=CORRECT if correct else -WRONG, missed=missed,
                    explanation=e["explain"], timed_out=says_phishing is None)


class LevelSession:
    """A level's emails and bookkeeping (pass rule, perfect-round bonus)."""

    def __init__(self, level, difficulty=1):
        self.level = level
        self.difficulty = difficulty
        self.emails = emails_for_level(level)
        self.index = 0
        self.results = []

    @property
    def current(self):
        return self.emails[self.index] if self.index < len(self.emails) else None

    def new_round(self):
        return EmailRound(self.current, self.difficulty)

    def record(self, correct):
        self.results.append(bool(correct))
        self.index += 1

    @property
    def finished(self):
        return self.index >= len(self.emails)

    @property
    def perfect(self):
        return self.finished and all(self.results)

    @property
    def passed(self):
        return self.finished and sum(self.results) / len(self.emails) >= PASS_RATIO

    @property
    def campaign_clues_found(self):
        return sum(1 for e in self.emails if e["campaign"])

"""Password Master puzzle engine. Pure Python: strength analysis, requirement checks,
logic-lock generation (guaranteed unique solution), pattern generation and level plans."""
import itertools
import random

COMMON = {"password", "123456", "qwerty", "letmein", "iloveyou", "admin", "welcome", "monkey", "dragon",
          "abc123", "football", "login", "master", "sunshine1", "princess", "trustno1"}
SEQUENCES = ["abc", "bcd", "cde", "123", "234", "345", "456", "567", "678", "789", "qwe", "wer", "asd", "zxc"]
SYMBOLS = set("!@#$%^&*()-_=+[]{};:'\",.<>/?\\|`~")

A_POINTS, PUZZLE_POINTS, WRONG_PENALTY, HINT_COST, NO_HINT_BONUS = 50, 100, 20, 15, 100


# ------------------------------------------------------------------ strength
def analyze(pw):
    lower = any(c.islower() for c in pw)
    upper = any(c.isupper() for c in pw)
    digit = any(c.isdigit() for c in pw)
    symbol = any(c in SYMBOLS for c in pw)
    low = pw.lower()
    issues = []
    if any(w in low for w in COMMON):
        issues.append("contains a very common password or word")
    if any(s in low for s in SEQUENCES):
        issues.append("contains an easy keyboard or number sequence")
    if any(len(set(pw[i:i + 3])) == 1 for i in range(len(pw) - 2)):
        issues.append("repeats the same character")
    if pw.isdigit():
        issues.append("uses only digits")
    if any(y in pw for y in ("19", "20")) and any(pw[i:i + 4].isdigit() and pw[i:i + 2] in ("19", "20")
                                                  for i in range(len(pw) - 3)):
        issues.append("includes a guessable year")
    return dict(length=len(pw), lower=lower, upper=upper, digit=digit, symbol=symbol,
                classes=sum([lower, upper, digit, symbol]), issues=issues)


def strength_score(pw):
    a = analyze(pw)
    s = min(a["length"], 16) * 4 + a["classes"] * 8
    for issue in a["issues"]:
        s -= {"contains a very common password or word": 35, "contains an easy keyboard or number sequence": 15,
              "repeats the same character": 15, "uses only digits": 20, "includes a guessable year": 10}[issue]
    return max(0, min(100, s))


def classify(pw):
    s = strength_score(pw)
    return "Weak" if s < 45 else ("Moderate" if s < 75 else "Strong")


def explain_strength(pw):
    a = analyze(pw)
    label = classify(pw)
    parts = [f"{a['length']} characters", f"{a['classes']} of 4 character types"]
    text = f"{label.upper()}: " + ", ".join(parts) + "."
    if a["issues"]:
        text += " Problems: " + "; ".join(a["issues"]) + "."
    elif label == "Strong":
        text += " Long, varied and not predictable: hard to guess or crack."
    else:
        text += " Longer and more varied would make it stronger."
    return text


CURATED = {
    "Weak": ["password", "123456", "qwerty123", "iloveyou1", "admin2024", "letmein"],
    "Moderate": ["Summer2024", "Blue!Sky9", "Sunshine#7", "Orange8Tiger"],
    "Strong": ["T7#kq!9Lm$2vXe", "correct-horse-battery-staple", "Mx9$vL2@qZ7!pR4w", "Rainy-Mango-Train-42"],
}


def make_classification(rng):
    label = rng.choice(["Weak", "Moderate", "Strong"])
    pw = rng.choice(CURATED[label])
    return dict(type="A", password=pw, answer=classify(pw), explain=explain_strength(pw))


# -------------------------------------------------------------- requirements
REQ_SETS = {
    1: dict(min_len=8, upper=True, lower=True, digit=True, symbol=False, forbid=["vault"]),
    2: dict(min_len=10, upper=True, lower=True, digit=True, symbol=True, forbid=["vault"]),
    3: dict(min_len=12, upper=True, lower=True, digit=True, symbol=True, forbid=["vault", "master"]),
    4: dict(min_len=12, upper=True, lower=True, digit=True, symbol=True, forbid=["vault", "master"]),
    5: dict(min_len=14, upper=True, lower=True, digit=True, symbol=True, forbid=["vault", "master", "infinity"]),
}


def check_requirements(pw, req):
    """Returns [(requirement text, satisfied)]."""
    a = analyze(pw)
    out = [(f"At least {req['min_len']} characters", a["length"] >= req["min_len"])]
    for key, text in (("upper", "An uppercase letter"), ("lower", "A lowercase letter"),
                      ("digit", "A digit"), ("symbol", "A symbol such as ! # $ %")):
        if req.get(key):
            out.append((text, a[key]))
    out.append(("Not a common password", not any(w in pw.lower() for w in COMMON)))
    for f in req["forbid"]:
        out.append((f"Does not contain '{f}'", f not in pw.lower()))
    out.append(("No character repeated 3 times in a row", "repeats the same character" not in a["issues"]))
    return out


def make_requirements(level, difficulty):
    req = dict(REQ_SETS[level])
    if difficulty == 2:
        req["min_len"] += 2
    return dict(type="B", req=req,
                explain="Length, variety and avoiding common words are what make a password hard to guess.")


# ------------------------------------------------------------------ logic lock
def _facts(code, n):
    """All true statements about the code, as (text, predicate)."""
    out = []
    pos = ["first", "second", "third", "fourth"]
    out.append((f"The digits add up to {sum(code)}.", lambda c, s=sum(code): sum(c) == s))
    for i in range(n):
        parity = "even" if code[i] % 2 == 0 else "odd"
        out.append((f"The {pos[i]} digit is {parity}.", lambda c, i=i, p=code[i] % 2: c[i] % 2 == p))
        out.append((f"The {pos[i]} digit is {'greater' if code[i] >= 5 else 'less'} than {4 if code[i] >= 5 else 5}.",
                    lambda c, i=i, hi=code[i] >= 5: (c[i] > 4) == hi))
        for j in range(n):
            if i != j and code[i] > code[j]:
                out.append((f"The {pos[i]} digit is larger than the {pos[j]} digit.", lambda c, i=i, j=j: c[i] > c[j]))
    for d in range(10):
        if d in code:
            out.append((f"The code contains the digit {d}.", lambda c, d=d: d in c))
        else:
            out.append((f"The code does not contain the digit {d}.", lambda c, d=d: d not in c))
    return out


def solutions(preds, n):
    return [c for c in itertools.product(range(10), repeat=n)
            if len(set(c)) == n and all(p(c) for p in preds)]


def make_lock(rng, n=3):
    """A code of n distinct digits plus clues that identify exactly one code."""
    code = tuple(rng.sample(range(10), n))
    facts = _facts(code, n)
    chosen, preds = [], []
    remaining = solutions([], n)
    while len(remaining) > 1:
        scored = []
        for text, pred in facts:
            left = [c for c in remaining if pred(c)]
            if len(left) < len(remaining):
                scored.append((len(left), rng.random(), text, pred))
        scored.sort(key=lambda t: (t[0], t[1]))
        _, _, text, pred = rng.choice(scored[:3])      # informative, but not always the same clue
        chosen.append(text)
        preds.append(pred)
        remaining = [c for c in remaining if pred(c)]
    assert solutions(preds, n) == [code]
    return dict(type="C", code=code, length=n, clues=chosen,
                explain="Each clue removes possibilities; only one code satisfies all of them.")


# ---------------------------------------------------------------------- pattern
def make_pattern(rng, level, difficulty):
    kinds = ["arith", "geom", "letters"]
    if level >= 3 or difficulty >= 1:
        kinds += ["square", "fib"]
    if level >= 4 or difficulty == 2:
        kinds += ["alt"]
    kind = rng.choice(kinds)
    if kind == "arith":
        a, d = rng.randint(1, 9), rng.randint(2, 9)
        seq = [a + d * i for i in range(6)]
        why = f"Each number adds {d}."
    elif kind == "geom":
        a, r = rng.randint(1, 4), rng.choice([2, 3])
        seq = [a * r ** i for i in range(6)]
        why = f"Each number is multiplied by {r}."
    elif kind == "square":
        s = rng.randint(1, 3)
        seq = [(s + i) ** 2 for i in range(6)]
        why = "These are consecutive square numbers."
    elif kind == "fib":
        a, b = rng.randint(1, 4), rng.randint(2, 6)
        seq = [a, b]
        while len(seq) < 6:
            seq.append(seq[-1] + seq[-2])
        why = "Each number is the sum of the two before it."
    elif kind == "alt":
        a, x, y = rng.randint(1, 9), rng.randint(2, 6), rng.randint(1, 3)
        seq = [a]
        for i in range(5):
            seq.append(seq[-1] + (x if i % 2 == 0 else -y))
        why = f"The pattern alternates: add {x}, then subtract {y}."
    else:
        step = rng.randint(1, 3)
        start = rng.randint(0, 25 - 6 * step)
        seq = [chr(65 + start + step * i) for i in range(6)]
        why = f"Each letter moves {step} place(s) forward in the alphabet."
    cut = rng.randint(4, 5)
    answer = seq[cut]
    shown = [str(x) for x in seq[:cut]] + ["?"]
    if kind == "letters":
        pool = {chr(65 + k) for k in range(26)} - {answer}
    else:
        pool = {answer + k for k in (-4, -3, -2, -1, 1, 2, 3, 4, 5) if answer + k > 0}
    wrong = rng.sample(sorted(pool, key=str), 3)
    options = wrong + [answer]
    rng.shuffle(options)
    return dict(type="D", kind=kind, shown=shown, answer=str(answer), options=[str(o) for o in options],
                explain=why, hint={"arith": "Look at the difference between neighbouring numbers.",
                                   "geom": "Try dividing a number by the one before it.",
                                   "square": "Think of numbers multiplied by themselves.",
                                   "fib": "Try adding two neighbouring numbers.",
                                   "alt": "Compare every second step: the change alternates.",
                                   "letters": "Count how many letters each step skips."}[kind])


# ------------------------------------------------------------------ level plan
PLANS = {1: "AAAB", 2: "DDDB", 3: "CCC", 4: "EEEA", 5: "ABCDE"}


def build_level(level, difficulty, seed=None, questions=None):
    """Returns the ordered challenge dicts for a level."""
    from games.password_master.security_challenges import make_question
    rng = random.Random(seed if seed is not None else level * 977 + difficulty * 31)
    out, used_pw, used_q = [], set(), set()
    for ch in PLANS[level]:
        if ch == "A":
            for _ in range(20):
                c = make_classification(rng)
                if c["password"] not in used_pw:
                    break
            used_pw.add(c["password"])
        elif ch == "B":
            c = make_requirements(level, difficulty)
        elif ch == "C":
            c = make_lock(rng, 3 + (1 if difficulty == 2 else 0))
        elif ch == "D":
            c = make_pattern(rng, level, difficulty)
        else:
            c = make_question(rng, used_q)
        out.append(c)
    return out

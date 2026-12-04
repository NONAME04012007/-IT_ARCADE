import random

import pytest

from test_menu_flow import make_arcade


def test_curated_passwords_match_their_labels(engine):
    from games.password_master.puzzle_system import CURATED, classify, strength_score
    for label, pws in CURATED.items():
        for pw in pws:
            assert classify(pw) == label, (pw, strength_score(pw))
    assert classify("") == "Weak"


def test_strength_properties(engine):
    from games.password_master.puzzle_system import analyze, classify, strength_score
    assert strength_score("Aa1!") < strength_score("Aa1!Aa1!bK9$")          # longer is stronger
    assert classify("password") == "Weak" and classify("aaaaaaaaaaaaaaaa") != "Strong"
    assert "common" in " ".join(analyze("MyPassword99!")["issues"])
    assert analyze("a1B!")["classes"] == 4


def test_requirements(engine):
    from games.password_master.puzzle_system import REQ_SETS, check_requirements
    req = REQ_SETS[2]
    assert all(ok for _, ok in check_requirements("Tulip#Garden7", req))
    bad = dict(check_requirements("tulip", req))
    assert not bad["At least 10 characters"] and not bad["An uppercase letter"]
    assert not dict(check_requirements("Vault#Garden77", req))["Does not contain 'vault'"]
    assert not all(ok for _, ok in check_requirements("Password123!", req))   # common password


@pytest.mark.parametrize("n", [3, 4])
def test_locks_have_exactly_one_solution(engine, n):
    from games.password_master.puzzle_system import make_lock, solutions
    import itertools
    for seed in range(25):
        lock = make_lock(random.Random(seed), n)
        assert len(set(lock["code"])) == n and len(lock["clues"]) <= 10
        # independent check: parse nothing, re-derive via brute force using the generator's own facts
        from games.password_master.puzzle_system import _facts
        preds = [p for t, p in _facts(lock["code"], n) if t in lock["clues"]]
        assert solutions(preds, n) == [lock["code"]]


def test_patterns_are_well_formed(engine):
    from games.password_master.puzzle_system import make_pattern
    for seed in range(200):
        p = make_pattern(random.Random(seed), random.randint(1, 5), random.randint(0, 2))
        assert p["answer"] in p["options"] and len(set(p["options"])) == 4 and p["shown"][-1] == "?"


def test_level_plans_and_question_bank(engine):
    from games.password_master.puzzle_system import build_level
    from games.password_master.security_challenges import QUESTIONS
    assert [len(build_level(l, 1)) for l in range(1, 6)] == [4, 4, 3, 4, 5]
    assert [c["type"] for c in build_level(5, 1)] == list("ABCDE")
    for q, opts, correct, why in QUESTIONS:
        assert len(opts) == 4 and 0 <= correct < 4 and why
    qs = [c for c in build_level(4, 1) if c["type"] == "E"]
    assert len({c["id"] for c in qs}) == len(qs)             # no repeated question in a level
    for c in qs:
        assert sum(ok for _, ok in c["options"]) == 1


def _open(engine, tmp_data, level, diff=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("password_master")
    engine.step(2)
    g = arcade.game
    g.difficulty = diff
    g.start_level(level)
    g.begin_level()
    return arcade, g


def _solve_current(g):
    ch = g.ch
    t = ch["type"]
    if t == "A":
        g._submit(True)
    elif t == "B":
        pw = "Tulip#Garden7xQ!" + "z9"
        for c in pw:
            g._on_char(c)
        g._submit_pw()
    elif t == "C":
        for d in ch["code"]:
            g._digit(d)
        g._submit_code()
    elif t == "D":
        g._submit(True)
    else:
        g._submit(True)


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_perfect_playthrough(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level)
    total = len(g.challenges)
    expected = sum(50 if c["type"] == "A" else 100 for c in g.challenges) + 100   # + no-hint bonus
    for _ in range(total):
        _solve_current(g)
        assert g.resolved
        g._next()
    assert g.state == "results"
    assert arcade.scores.level_best("password_master", level) == expected
    assert arcade.profile.is_level_completed("password_master", level)


def test_wrong_answers_penalise_then_reveal(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 3, 1)                 # logic locks, 2 tries
    g.level_score = 100
    ch = g.ch
    wrong = tuple((d + 1) % 10 for d in ch["code"])
    for d in wrong:
        g._digit(d)
    g._submit_code()
    assert g.level_score == 80 and not g.resolved and g.wrong == 1
    for d in wrong:
        g._digit(d)
    g._submit_code()
    assert g.resolved and g.level_score == 60                  # revealed after the second miss


def test_logic_lock_controls_align_and_frames_do_not_overlap(engine, tmp_data):
    _, g = _open(engine, tmp_data, 3)
    controls = [g.hint_btn[0], g.clear_btn, g.enter_btn]

    assert len({control.position.y for control in controls}) == 1
    for left, right in zip(controls, controls[1:]):
        left_edge = left.position.x + (left.scale.x + 0.006) / 2
        right_edge = right.position.x - (right.scale.x + 0.006) / 2
        assert left_edge < right_edge

    challenge_border = g.cp.children[0]
    message_border = next(child for child in g.screen.children
                          if child.position.y < -0.3 and child.scale.x > 1.5)
    assert challenge_border.position.y - challenge_border.scale.y / 2 > (
        message_border.position.y + message_border.scale.y / 2)

    g._submit(True)
    assert g.next_btn is g.enter_btn
    g.next_btn.on_click()
    assert g.idx == 1


def test_hints_cost_points_and_remove_bonus(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 3)
    g.level_score = 50
    g.hint()
    assert g.level_score == 35 and g.level_hints == 1
    assert g.hints_here == 1
    for _ in range(len(g.challenges)):
        _solve_current(g)
        g._next()
    assert g.state == "results"
    assert arcade.scores.level_best("password_master", 3) == 35 + 300   # no hint bonus


def test_typing_and_backspace(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    while g.ch["type"] != "B":
        g._submit(True); g._next()
    for c in "abc":
        g._on_char(c)
    g.handle_key("backspace")
    assert g.entered == "ab"
    for c in "x" * 50:
        g._on_char(c)
    assert len(g.entered) == 32

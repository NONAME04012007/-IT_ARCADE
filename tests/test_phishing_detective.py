import pytest

from test_menu_flow import make_arcade


def test_scenarios_are_consistent(engine):
    from games.phishing_detective.scenarios import EMAILS, emails_for_level
    from games.phishing_detective.email_system import fields
    assert [len(emails_for_level(l)) for l in range(1, 6)][0] == 5
    for e in EMAILS:
        keys = [k for k, _, _ in fields(e)]
        if e["phish"]:
            assert e["clues"], e["id"]
            assert set(e["clues"]) <= set(keys), e["id"]       # every clue points at a real field
        else:
            assert not e["clues"], e["id"]
        # safety: only reserved fictional TLDs; no real domains
        assert e["addr"].rsplit(".", 1)[-1] in ("example", "test"), e["addr"]
        if e["link"]:
            assert e["link"][1].split("/")[2].rsplit(".", 1)[-1] in ("example", "test")
    for lv in range(1, 6):
        es = emails_for_level(lv)
        assert any(e["phish"] for e in es) and any(not e["phish"] for e in es)


def test_round_scoring_and_hint(engine):
    from games.phishing_detective.email_system import EmailRound
    from games.phishing_detective.scenarios import EMAILS
    e = next(x for x in EMAILS if x["id"] == "1a")
    r = EmailRound(e, 1)
    assert r.inspect("sender")["points"] == 25
    assert r.inspect("sender")["points"] == 0              # a clue only pays once
    assert r.inspect("p1")["kind"] == "clue"
    assert "look closely" in r.hint().lower()
    res = r.classify(True)
    assert res["correct"] and res["points"] == 100 and r.done
    assert EmailRound(e, 1).classify(False)["points"] == -25
    assert EmailRound(e, 1).classify(None)["timed_out"]


def test_difficulty_changes_gameplay(engine):
    from games.phishing_detective.email_system import EmailRound, EXPERT_SECONDS
    from games.phishing_detective.scenarios import EMAILS
    e = next(x for x in EMAILS if x["id"] == "3a")
    b, i, x = EmailRound(e, 0), EmailRound(e, 1), EmailRound(e, 2)
    assert len(b.found) == 1 and not i.found                  # beginner pre-marks one clue
    assert x.time_left == EXPERT_SECONDS and i.time_left is None
    assert "<" not in x.rows()[0][2] and "<" in i.rows()[0][2]   # expert hides the address
    x.inspect("sender")
    assert "<" in x.rows()[0][2]
    assert x.tick(EXPERT_SECONDS)                              # timer expires


def test_level_pass_and_perfect(engine):
    from games.phishing_detective.email_system import LevelSession
    s = LevelSession(1, 1)
    for _ in s.emails:
        s.record(True)
    assert s.finished and s.passed and s.perfect
    s = LevelSession(1, 1)
    for ok in (True, True, True, False, False):
        s.record(ok)
    assert s.passed and not s.perfect
    s = LevelSession(1, 1)
    for ok in (True, True, False, False, False):
        s.record(ok)
    assert not s.passed


def _open(engine, tmp_data, level=1, difficulty=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("phishing_detective")
    engine.step(2)
    g = arcade.game
    assert g is not None and g.game_id == "phishing_detective"
    g.difficulty = difficulty
    g.start_level(level)
    g.begin_level()
    return arcade, g


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_perfect_playthrough_each_level(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level)
    from games.phishing_detective.email_system import fields
    while not g.session.finished:
        e = g.round.email
        for k, _, _ in fields(e):
            g.on_inspect(k)
        g.on_classify(e["phish"])
        g.on_next()
    if level == 5:
        assert g.in_report
        g.on_report_pick(0)
    assert g.state == "results", g.state
    assert arcade.profile.is_level_completed("phishing_detective", level)
    # every email right (100) + perfect round (100) at minimum
    assert arcade.scores.level_best("phishing_detective", level) >= 100 * len(g.session.emails) + 100
    assert "MISSION COMPLETE" in engine.screen_text()


def test_all_wrong_fails_and_penalties_floor_at_zero(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    while not g.session.finished:
        g.on_classify(not g.round.email["phish"])
        g.on_next()
    assert g.state == "gameover" and g.level_score == 0
    assert "GAME OVER" in engine.screen_text()


def test_hint_costs_points_and_expert_timeout(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1, difficulty=2)
    g.level_score = 50
    g.on_hint()
    assert g.level_score == 40 and g.level_hints == 1
    engine.step(int(46 / 0.5), 0.5)                      # let the expert timer run out
    assert g.round.done and g.round.correct is False
    assert g.session.index == 1

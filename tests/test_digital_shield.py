import random

import pytest

from test_menu_flow import make_arcade


def test_path_and_threat_movement(engine):
    from games.digital_shield.threats import Path, Threat
    p = Path([(0, 0), (4, 0), (4, 3)], 0)
    assert p.total == 7 and p.pos_at(2) == (2, 0) and p.pos_at(5.5) == (4, 1.5)
    t = Threat("packet", p)
    for _ in range(200):
        t.step(0.05)
    assert t.leaked and not t.alive


def test_every_map_is_valid(engine):
    from games.digital_shield.defense_system import COLS, MAPS, ROWS, path_tiles
    for lv, paths in MAPS.items():
        for pts in paths:
            for (c, r) in pts:
                assert 0 <= c < COLS and 0 <= r < ROWS
            for (a, b) in zip(pts, pts[1:]):
                assert a[0] == b[0] or a[1] == b[1], (lv, a, b)    # axis aligned
    assert len(MAPS[3]) == 3


def test_placement_rules_and_energy(engine):
    from games.digital_shield.defense_system import DefenseSystem, MAPS
    d = DefenseSystem(1, 1)
    path_tile = MAPS[1][0][0]
    assert not d.place("firewall", path_tile)[0]               # not on the data path
    assert d.place("firewall", (2, 3))[0]
    assert not d.place("filter", (2, 3))[0]                    # occupied
    e0 = d.energy
    d.energy = 10
    assert not d.place("scanner", (6, 3))[0] and d.energy == 10   # too expensive, nothing spent
    assert e0 == 160 - 50


def test_stealth_needs_detector(engine):
    from games.digital_shield.defense_system import DefenseSystem
    d = DefenseSystem(3, 1)
    d.place("firewall", (3, 0))
    th = d.spawn("intruder", 0)
    th.dist = 3.0
    shots = [e for _ in range(20) for e in d.update(0.05) if e[0] == "shot"]
    assert not shots and not th.visible                         # firewall cannot target it
    d.place("filter", (4, 0))
    ev = [e for _ in range(40) for e in d.update(0.05)]
    assert any(e[0] == "shot" for e in ev)                      # revealed by the filter


def test_shield_absorbs_leak(engine):
    from games.digital_shield.defense_system import DefenseSystem, MAPS
    d = DefenseSystem(1, 1)
    node = d.nodes[0]
    d.place("shield", (10, 4))
    for _ in range(100):
        d.update(0.1)
    assert node.shield_max == 40 and node.shield >= 40 - 1e-6
    th = d.spawn("packet", 0)
    th.dist = th.path.total - 0.01
    before = d.integrity
    ev = d.update(0.1)
    assert any(e[0] == "leak" for e in ev) and d.integrity == before and node.hits == 0
    assert d.protected_nodes == 1


def test_leak_damages_integrity(engine):
    from games.digital_shield.defense_system import DefenseSystem
    d = DefenseSystem(1, 1)
    th = d.spawn("integrity", 0)
    th.dist = th.path.total - 0.01
    d.update(0.1)
    assert d.integrity == 120 - 25 and d.nodes[0].hits == 1 and d.protected_nodes == 0


def test_waves_are_deterministic_and_scale(engine):
    from games.digital_shield.defense_system import make_waves
    from games.digital_shield.threats import UNLOCKED
    assert make_waves(2, 1) == make_waves(2, 1)
    for lv in range(1, 6):
        w = make_waves(lv, 1)
        assert [len(x) for x in w] == sorted(len(x) for x in w)
        kinds = {k for wave in w for _, k, _ in wave}
        assert kinds == set(UNLOCKED[lv]) or kinds <= set(UNLOCKED[lv])
        assert {k for _, k, _ in w[-1]} == set(UNLOCKED[lv])
    assert len(make_waves(5, 1)) == 6


def test_firewall_records(engine):
    from games.digital_shield.firewall import ANSWERS, RECORDS, evaluate, pick
    assert {r["answer"] for r in RECORDS} == set(ANSWERS)
    for r in RECORDS:
        assert evaluate(r, r["answer"])[0]
        assert not evaluate(r, "Allowed" if r["answer"] != "Allowed" else "Blocked")[0]
        for ip in (r["src"], r["dst"]):
            assert ip.startswith(("10.", "192.0.2.", "198.51.100.", "203.0.113."))   # no real addresses
    for lv in range(1, 6):
        recs = pick(lv, random.Random(1))
        assert len(recs) == 3
    assert not any(r["answer"] == "Flagged" for r in pick(1, random.Random(1)))


def _open(engine, tmp_data, level, diff=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("digital_shield")
    engine.step(2)
    g = arcade.game
    g.difficulty = diff
    g.start_level(level)
    g.begin_level()
    return arcade, g


def _bot_defend(g, tiles):
    """Place a sensible defence: towers on the given tiles in priority order."""
    for kind, tile in tiles:
        g.selected = kind
        g.tile_clicked(tile)


PLANS = {
    1: [("firewall", (3, 2)), ("firewall", (5, 4)), ("firewall", (5, 3)), ("firewall", (3, 3)), ("monitor", (5, 2))],
    2: [("firewall", (2, 3)), ("firewall", (4, 3)), ("filter", (4, 2)), ("firewall", (7, 3)), ("firewall", (9, 3))],
    3: [("firewall", (6, 2)), ("filter", (5, 2)), ("firewall", (4, 4)), ("firewall", (2, 4)), ("shield", (8, 5)),
        ("firewall", (8, 2)), ("monitor", (10, 4))],
}


@pytest.mark.parametrize("level", [1, 2, 3])
def test_levels_winnable_by_simple_strategy(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level, 0)
    g.defense.energy = 9999
    _bot_defend(g, PLANS[level])
    guard = 0
    while g.state == "playing" and guard < 4000:
        guard += 1
        g.defense.energy = max(g.defense.energy, 200)
        if g.phase == "build":
            g.start_wave()
        if g.phase == "challenge":
            for _ in range(3):
                rec = g.console.records[g.console.i]
                g.console.answer(rec["answer"])
                g.console.advance()
        engine.step(1, 0.1)
    assert g.state == "results", (g.state, g.defense and g.defense.integrity)
    assert arcade.profile.is_level_completed("digital_shield", level)


def test_no_defense_fails(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1, 2)
    for _ in range(6000):
        if g.state != "playing":
            break
        if g.phase == "build":
            g.start_wave()
        if g.phase == "challenge":
            g.console.answer("Allowed")
            for _ in range(3):
                g.console.advance()
        engine.step(1, 0.1)
    assert g.state == "gameover" and "GAME OVER" in engine.screen_text()


def test_final_wave_completion_does_not_refresh_cleared_game_ui(engine, tmp_data, monkeypatch):
    arcade, g = _open(engine, tmp_data, 1)
    g.wave_idx = len(g.waves) - 1
    g._open_console()
    refreshed = []
    monkeypatch.setattr(g, "_refresh_ui", lambda: refreshed.append(True))

    g._console_done()

    assert g.state == "results"
    assert not refreshed
    assert "MISSION COMPLETE" in engine.screen_text()


def test_firewall_panel_and_answer_buttons_keep_consistent_spacing(engine, tmp_data):
    _, g = _open(engine, tmp_data, 1)
    g._open_console()

    console_frame = next(child for child in g.console.root.children
                         if child.model == "quad" and child.scale.x > 1.5)
    dialogue_top = g.hud["msg_bg"].position.y + g.hud["msg_bg"].scale.y / 2
    console_bottom = g.console.root.position.y + console_frame.position.y - console_frame.scale.y / 2
    answer_buttons = [child for child in g.console.actions.children if child.name == "button"]

    assert console_bottom > dialogue_top
    assert len({button.position.y for button in answer_buttons}) == 1


def test_hint_and_hotkeys(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 3)
    g.level_score = 30
    g.handle_key("3")
    assert g.selected == "shield"
    g.hint()
    assert g.level_score == 20 and g.level_hints == 1

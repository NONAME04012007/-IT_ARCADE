"""Code Runner: physics rules, level layouts (including bot playthroughs) and the game flow."""
import json

import pytest

from games.code_runner import physics as ph
from games.code_runner.levels import THEMES, build_level, validate_level
from games.code_runner.physics import Hazard, Item, LevelData, Platform, RunnerWorld
from test_menu_flow import make_arcade

DT = 1 / 60


def flat(length=60.0, extra=()):
    lv = LevelData(1, THEMES[1])
    lv.platforms.append(Platform(0, 0, length, h=7, kind="solid"))
    lv.platforms.extend(extra)
    lv.length, lv.finish_x, lv.start = length, length - 5, (2.0, 0.0)
    return lv


def run(world, seconds, move=0, jump_at=None):
    ev = []
    for i in range(int(seconds / DT)):
        ev += world.update(DT, move, jump_at is not None and i == jump_at)
    return ev


def names(events):
    return [e[0] for e in events]


# ------------------------------------------------------------------ movement
def test_player_moves_left_and_right_at_the_difficulty_speed():
    for d in range(3):
        w = RunnerWorld(flat(), d)
        run(w, 0.5, move=1)
        assert w.px == pytest.approx(2.0 + 0.5 * ph.PARAMS[d]["speed"], abs=0.1)
        x = w.px
        run(w, 0.5, move=-1)
        assert w.px == pytest.approx(x - 0.5 * ph.PARAMS[d]["speed"], abs=0.1)
    w = RunnerWorld(flat(), 1)
    run(w, 0.3, move=-1)
    assert w.facing == -1
    run(w, 0.3, move=1)
    assert w.facing == 1


def test_standing_still_and_world_bounds():
    w = RunnerWorld(flat(), 1)
    run(w, 1.0)
    assert w.px == pytest.approx(2.0) and w.py == 0.0 and w.on_ground
    run(w, 3.0, move=-1)
    assert w.px == pytest.approx(ph.LEFT_LIMIT)
    run(w, 20.0, move=1)
    assert w.px <= w.level.length - 0.3 + 1e-9 or w.finished


# ------------------------------------------------------------------ jumping and gravity
def test_jump_reaches_the_expected_height_and_lands_again():
    for d in range(3):
        w = RunnerWorld(flat(), d)
        run(w, 0.2)
        peak, ev = 0.0, []
        for i in range(int(1.2 / DT)):
            ev += w.update(DT, 0, i == 0)
            peak = max(peak, w.py)
        assert peak == pytest.approx(ph.jump_apex(ph.PARAMS[d]), abs=0.12)
        assert "jump" in names(ev) and "land" in names(ev)
        assert w.on_ground and w.py == 0.0 and w.vy == 0.0


def test_gravity_pulls_a_falling_player_down_to_the_ground():
    lv = flat()
    w = RunnerWorld(lv, 1)
    w.py = 6.0
    w.on_ground = False
    run(w, 1.5)
    assert w.py == 0.0 and w.on_ground
    assert ph.GRAVITY < 0


def test_cannot_jump_in_mid_air_but_coyote_time_allows_a_late_jump():
    w = RunnerWorld(flat(), 1)
    w.py = 4.0
    w.on_ground = False
    w.update(DT, 0, True)                       # mid-air press is only buffered
    assert w.vy < ph.PARAMS[1]["jump_v"] - 1
    lv = flat(20, ())
    lv.platforms[0] = Platform(0, 0, 8, h=7, kind="solid")                # edge at x = 8
    w = RunnerWorld(lv, 1)
    w.px = 7.9
    ev = []
    for i in range(30):
        ev += w.update(DT, 1, False)
        if w.px > 8.4 and not w.on_ground:     # walked off the edge
            break
    assert not w.on_ground and w.coyote > 0
    ev = w.update(DT, 1, True)
    assert "jump" in names(ev)                  # still allowed: coyote time


def test_jump_buffer_jumps_as_soon_as_we_land():
    w = RunnerWorld(flat(), 1)
    w.py, w.on_ground = 0.15, False
    ev = []
    ev += w.update(DT, 0, True)                 # pressed just before landing
    ev += run(w, 0.2)
    assert "jump" in names(ev)


# ------------------------------------------------------------------ collision
def test_player_lands_on_a_floating_platform_and_never_falls_through():
    plat = Platform(5, 3.0, 4, h=0.5, kind="oneway")
    w = RunnerWorld(flat(extra=[plat]), 1)
    w.px, w.py, w.on_ground = 7.0, 12.0, False
    run(w, 2.0)
    assert w.py == pytest.approx(3.0) and w.ground is w.platforms[-1]
    # terminal-velocity drop onto a thin platform
    w2 = RunnerWorld(flat(extra=[Platform(5, 3.0, 4, h=0.1, kind="oneway")]), 1)
    w2.px, w2.py, w2.vy, w2.on_ground = 7.0, 40.0, -26.0, False
    run(w2, 3.0)
    assert w2.py == pytest.approx(3.0)


def test_one_way_platform_can_be_jumped_through_from_below():
    plat = Platform(5, 2.0, 4, h=0.5, kind="oneway")
    w = RunnerWorld(flat(extra=[plat]), 1)
    w.px, w.py = 7.0, 0.0
    peak = 0
    for i in range(int(1.0 / DT)):
        w.update(DT, 0, i == 0)
        peak = max(peak, w.py)
    assert w.py == pytest.approx(2.0) and w.ground is w.platforms[-1] and peak > 2.0


def test_solid_block_blocks_sideways_and_bumps_the_head():
    block = Platform(8, 1.0, 2, h=1.0, kind="solid")
    w = RunnerWorld(flat(extra=[block]), 1)
    run(w, 2.0, move=1)
    assert w.px == pytest.approx(8 - ph.PLAYER_W / 2, abs=0.02)         # stopped by the wall
    ceiling = Platform(12, 3.0, 4, h=1.0, kind="solid")                 # underside at y = 2
    w = RunnerWorld(flat(extra=[ceiling]), 1)
    w.px = 14.0
    for i in range(int(0.6 / DT)):
        w.update(DT, 0, i == 0)
        assert w.py + ph.PLAYER_H <= 2.0 + 1e-6
    assert w.vy <= 0 or not w.on_ground


def test_can_step_onto_a_block_by_jumping():
    block = Platform(8, 1.0, 3, h=1.0, kind="solid")
    w = RunnerWorld(flat(extra=[block]), 1)
    w.px = 7.5
    for i in range(int(1.5 / DT)):
        w.update(DT, 1 if 18 <= i < 30 else 0, i == 0)           # jump straight up, then step over
    assert w.py == pytest.approx(1.0) and w.on_ground and 8 < w.px < 11.3


def test_moving_platform_carries_the_player():
    mp = Platform(10, 1.0, 3, h=0.5, kind="moving", ax=2.0, period=4.0)
    w = RunnerWorld(flat(extra=[mp]), 1)
    wmp = w.platforms[-1]
    w.px, w.py, w.on_ground = 11.5, 2.0, False
    run(w, 0.5)
    assert w.ground is wmp
    base = w.px - wmp.left
    lefts, offsets = [], []
    for _ in range(int(3.0 / DT)):
        w.update(DT)
        offsets.append((w.px - wmp.left) - base)
        lefts.append(wmp.left)
    assert w.ground is wmp and max(abs(o) for o in offsets) < 0.05      # rides along horizontally
    assert max(lefts) - min(lefts) > 2.0                                 # and the platform really moved
    lift = Platform(20, 1.0, 3, h=0.5, kind="moving", ay=1.5, period=4.0)
    w = RunnerWorld(flat(extra=[lift]), 1)
    wl = w.platforms[-1]
    w.px, w.py, w.on_ground = 21.5, 3.0, False
    ys = []
    for _ in range(int(2.0 / DT)):
        w.update(DT)
        ys.append(w.py - wl.top)
    assert max(abs(y) for y in ys[30:]) < 0.05 and w.ground is wl


def test_falling_platform_drops_after_the_difficulty_delay_and_resets_on_respawn():
    for d in range(3):
        fp = Platform(10, 2.0, 3, h=0.5, kind="falling", fall_delay=ph.PARAMS[d]["fall_delay"])
        w = RunnerWorld(flat(extra=[fp]), d)
        w.px, w.py, w.on_ground = 11.5, 3.0, False
        run(w, 0.35)
        plat = next(p for p in w.platforms if p.kind == "falling")
        assert plat.state == "shaking"
        run(w, ph.PARAMS[d]["fall_delay"] + 0.1 - 0.15)
        assert plat.state == "falling"
        run(w, 0.5)
        assert plat.top < 2.0 - 0.5
    assert ph.PARAMS[0]["fall_delay"] > ph.PARAMS[1]["fall_delay"] > ph.PARAMS[2]["fall_delay"]
    w.respawn()
    assert all(p.state == "idle" and p.top == p.base_top for p in w.platforms if p.kind == "falling")


# ------------------------------------------------------------------ collectibles
def test_collectibles_are_detected_once_and_award_points():
    lv = flat()
    for i, kind in enumerate(ph.ITEM_ORDER):
        lv.items.append(Item(kind, 4 + i * 2, 1.0))
    w = RunnerWorld(lv, 1)
    ev = run(w, 3.0, move=1)
    got = [e[1].kind for e in ev if e[0] == "collect"]
    assert got == list(ph.ITEM_ORDER)
    assert w.points == sum(v[0] for v in ph.ITEM_KINDS.values()) == 235
    assert w.items_collected == 5 and all(w.collected[k] == 1 for k in ph.ITEM_ORDER)
    run(w, 1.0, move=-1)
    assert w.items_collected == 5                                        # not collected twice


def test_item_out_of_reach_is_not_collected():
    lv = flat()
    lv.items.append(Item("coin", 5, 4.5))
    w = RunnerWorld(lv, 1)
    run(w, 2.0, move=1)
    assert w.items_collected == 0


# ------------------------------------------------------------------ hazards, lives
def test_spike_costs_a_life_respawns_and_gives_short_invulnerability():
    lv = flat()
    lv.hazards.append(Hazard("spike", 6, 0.3, w=0.7, h=0.6))
    w = RunnerWorld(lv, 1)
    ev = []
    for _ in range(int(2.0 / DT)):
        ev = w.update(DT, 1, False)
        if "lost_life" in names(ev):
            break
    assert "lost_life" in names(ev) and w.lives == w.max_lives - 1 and w.deaths == 1
    assert w.px == pytest.approx(2.0) and w.invuln == pytest.approx(ph.INVULN_TIME)
    ev = run(w, 0.5, move=1)                                             # invulnerable: no second hit
    assert "lost_life" not in names(ev) and w.lives == w.max_lives - 1


def test_jumping_over_a_spike_is_safe():
    lv = flat()
    lv.hazards.append(Hazard("spike", 6, 0.3, w=0.7, h=0.6))
    w = RunnerWorld(lv, 1)
    run(w, 0.25, move=1)
    ev = []
    for i in range(int(1.0 / DT)):
        ev += w.update(DT, 1, i == 0)
    assert "lost_life" not in names(ev) and w.px > 7


def test_stomping_a_bug_defeats_it_but_touching_from_the_side_hurts():
    lv = flat()
    lv.hazards.append(Hazard("bug", 8, 0.4, w=0.8, h=0.8, x0=8, x1=8, speed=0))
    w = RunnerWorld(lv, 1)
    w.px, w.py, w.vy, w.on_ground = 8.0, 2.5, -8.0, False
    ev = run(w, 0.4)
    assert "stomp" in names(ev) and w.stomps == 1 and w.points == ph.STOMP_POINTS and w.lives == w.max_lives
    assert not w.hazards[0].alive
    lv2 = flat()
    lv2.hazards.append(Hazard("bug", 8, 0.4, w=0.8, h=0.8, x0=8, x1=8, speed=0))
    w2 = RunnerWorld(lv2, 1)
    ev = run(w2, 1.5, move=1)
    assert "lost_life" in names(ev)


def test_bug_patrols_between_its_limits_and_speed_scales_with_difficulty():
    hz = Hazard("bug", 10, 0.4, x0=10, x1=14, speed=2.0)
    for i in range(int(8 / DT)):
        hz.update(DT, i * DT)
        assert 10 - 1e-9 <= hz.x <= 14 + 1e-9
    assert ph.PARAMS[0]["hazard_speed"] < ph.PARAMS[1]["hazard_speed"] < ph.PARAMS[2]["hazard_speed"]
    assert ph.PARAMS[0]["platform_speed"] < ph.PARAMS[1]["platform_speed"] < ph.PARAMS[2]["platform_speed"]


def test_flame_cycles_and_only_hurts_while_active():
    hz = Hazard("flame", 6, 1.1, w=0.9, h=2.2, period=3.0, on_frac=0.5)
    states = []
    for i in range(int(3.0 / DT)):
        hz.update(DT, i * DT)
        states.append(hz.active)
    assert any(states) and not all(states)
    assert 0.4 < sum(states) / len(states) < 0.6


def test_orb_bobs_vertically():
    hz = Hazard("orb", 6, 3.0, amp=1.0, period=2.0)
    ys = []
    for i in range(int(2.0 / DT)):
        hz.update(DT, i * DT)
        ys.append(hz.y)
    assert max(ys) == pytest.approx(4.0, abs=0.05) and min(ys) == pytest.approx(2.0, abs=0.05)


def test_falling_into_a_gap_loses_a_life_and_returns_to_the_checkpoint():
    lv = LevelData(1, THEMES[1])
    lv.platforms += [Platform(0, 0, 10, h=7), Platform(16, 0, 20, h=7)]
    lv.checkpoints = [(6.0, 0.0)]
    lv.length, lv.finish_x, lv.start = 40, 35, (2.0, 0.0)
    w = RunnerWorld(lv, 1)
    ev = []
    for _ in range(int(4.0 / DT)):
        ev = w.update(DT, 1, False)
        if ("lost_life", "fell") in ev:
            break
    assert ("lost_life", "fell") in ev
    assert w.checkpoint == 0 and w.lives == w.max_lives - 1
    assert w.px == pytest.approx(6.0, abs=0.2) and w.py == pytest.approx(0.0, abs=0.2)   # at the flag


def test_all_lives_lost_ends_the_game_and_stops_updating():
    lv = flat()
    lv.hazards.append(Hazard("spike", 6, 0.3, w=0.7, h=0.6))
    w = RunnerWorld(lv, 2)
    over = []
    for _ in range(w.max_lives):
        w.invuln = 0
        w.px = 5.5
        over += w.update(0.2, 1)
    assert w.lives == 0 and w.game_over and ("game_over",) in over
    x = w.px
    assert w.update(1.0, 1) == [] and w.px == x
    assert [ph.PARAMS[d]["lives"] for d in range(3)] == [5, 4, 3]


# ------------------------------------------------------------------ finish / progress
def test_finish_line_detection_and_progress():
    w = RunnerWorld(flat(40), 1)
    assert w.progress == 0.0 and not w.finished
    run(w, 2.0, move=1)
    assert 0.0 < w.progress < 1.0 and not w.finished
    ev = run(w, 8.0, move=1)
    assert w.finished and ("finish",) in ev and w.progress == 1.0
    assert w.px >= w.level.finish_x


# ------------------------------------------------------------------ level layouts
def test_story_has_five_named_levels_and_unique_themes():
    from games.code_runner.main import CodeRunnerGame
    info = CodeRunnerGame.INFO
    assert info["id"] == "code_runner" and info["number"] == 9 and len(info["levels"]) == 5
    assert [l["name"] for l in info["levels"]] == ["IT Campus", "Hardware Factory", "Software City",
                                                   "Cybersecurity Zone", "Digital World"]
    assert len({THEMES[n]["sky"] for n in THEMES}) == 5 and len({THEMES[n]["deco"] for n in THEMES}) == 5


@pytest.mark.parametrize("number", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("diff", [0, 1, 2])
def test_every_layout_is_statically_fair(number, diff):
    lv = build_level(number, diff)
    assert validate_level(lv, diff) == []
    assert len(lv.items) >= 20 and lv.finish_x > lv.start[0] + 90
    kinds = {i.kind for i in lv.items}
    assert {"coin", "usb"} <= kinds


def test_every_item_type_appears_and_levels_get_harder():
    seen = set()
    for n in range(1, 6):
        seen |= {i.kind for i in build_level(n, 1).items}
    assert seen == set(ph.ITEM_ORDER)
    def obstacles(n):
        lv = build_level(n, 1)
        return len(lv.hazards) + sum(1 for p in lv.platforms if p.dynamic)
    counts = [obstacles(n) for n in range(1, 6)]
    assert counts[0] == min(counts) and counts[4] == max(counts) and counts[3] > counts[0]
    lengths = [build_level(n, 1).length for n in range(1, 6)]
    assert lengths[0] < lengths[4]
    kinds = {n: {p.kind for p in build_level(n, 1).platforms} for n in range(1, 6)}
    assert "moving" not in kinds[1] and "moving" in kinds[2] and "falling" in kinds[2]
    assert {h.kind for h in build_level(4, 1).hazards} >= {"flame", "orb", "spike", "bug"}


def test_layouts_differ_between_levels_and_expert_is_harder_than_beginner():
    shapes = {tuple((p.kind, round(p.left), round(p.top)) for p in build_level(n, 1).platforms)
              for n in range(1, 6)}
    assert len(shapes) == 5
    for n in range(1, 6):
        b, e = build_level(n, 0), build_level(n, 2)
        assert e.length > b.length
        assert sum(l["gap"] for l in e.links) > sum(l["gap"] for l in b.links)
        assert len(e.platforms) >= len(b.platforms) and len(e.hazards) >= len(b.hazards)


def test_validator_detects_an_impossible_gap():
    lv = build_level(1, 1)
    lv.links.append(dict(gap=9.0, dy=0.0, kind="ground"))
    assert any("not reachable" in p for p in validate_level(lv, 1))
    lv = build_level(1, 1)
    lv.links.append(dict(gap=1.0, dy=5.0, kind="hop"))
    assert any("too high" in p for p in validate_level(lv, 1))


@pytest.mark.parametrize("number", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("diff", [0, 1, 2])
def test_bot_can_finish_every_level_at_every_difficulty_without_dying(number, diff):
    """A look-ahead bot using only left/right/jump on the real physics completes every level."""
    import runner_bot
    w = runner_bot.play(build_level(number, diff), diff)
    assert w.finished and not w.game_over
    assert w.deaths == 0
    assert w.items_collected > 0


# ------------------------------------------------------------------ game inside the arcade
def _open(engine, tmp_data, diff=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("code_runner")
    engine.step(3)
    g = arcade.game
    g.difficulty = diff
    return arcade, g


def test_hud_contains_all_required_information(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.start_level(2)
    g.begin_level()
    engine.step(10, 0.016)
    txt = engine.screen_text()
    for part in ("SCORE", "L2", "Hardware Factory", "Lives", "Items", "Progress", "FINISH", "LIVES", "00:0"):
        assert part in txt, part


def test_keyboard_controls_move_jump_and_camera_follows(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.step(5, 0.016)
    x0 = g.world.px
    for key in ("d", "right arrow"):
        engine.held_keys[key] = 1
        engine.step(30, 0.016)
        engine.held_keys[key] = 0
    assert g.world.px > x0 + 4
    cam0 = engine.camera.x
    engine.held_keys["right arrow"] = 1
    engine.step(60, 0.016)                                               # stays before the first gap
    engine.held_keys["right arrow"] = 0
    assert g.world.lives == g.world.max_lives
    assert engine.camera.x > cam0 + 2
    assert abs(engine.camera.x - (g.world.px + 2)) < 4                  # smooth, not snapped
    engine.held_keys["a"] = 1
    x = g.world.px
    engine.step(20, 0.016)
    engine.held_keys["a"] = 0
    assert g.world.px < x and g.world.facing == -1
    y = g.world.py
    engine.press("space")
    engine.step(15, 0.016)
    assert g.world.py > y + 0.5 and not g.world.on_ground


def test_pause_blocks_movement_and_resume_works(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.held_keys["d"] = 1
    engine.step(10, 0.016)
    g.pause()
    x = g.world.px
    engine.step(30, 0.016)
    assert g.world.px == x
    engine.press("space")
    assert not g._jump_req
    g.resume()
    engine.step(10, 0.016)
    engine.held_keys["d"] = 0
    assert g.world.px > x


def test_collecting_scores_and_losing_a_life_applies_the_penalty(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    g.world.items.append(Item("usb", g.world.px + 0.5, 0.5))
    g._build_items()
    engine.step(40, 0.016)
    assert g.level_score == 25 and g.level_correct == 1
    lives = g.world.lives
    g.world.py = ph.KILL_Y - 1
    engine.step(2, 0.016)
    assert g.world.lives == lives - 1 and g.level_score == 0 and g.level_incorrect == 1


def test_finish_shows_results_and_saves_everything(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.start_level(1)
    g.begin_level()
    g.world.px = g.world.level.finish_x - 0.1
    g.world.items[0].x, g.world.items[0].y = g.world.px + 0.1, 0.5
    engine.held_keys["d"] = 1
    engine.step(30, 0.016)
    engine.held_keys["d"] = 0
    assert g.state == "results"
    txt = engine.screen_text()
    for part in ("MISSION COMPLETE", "FINAL SCORE", "BEST SCORE", "ITEMS COLLECTED", "COMPLETION TIME",
                 "LIVES REMAINING", "NEXT LEVEL"):
        assert part in txt, part
    assert arcade.profile.is_level_completed("code_runner", 1)
    assert arcade.profile.unlocked_level("code_runner") == 2
    best = arcade.scores.level_best("code_runner", 1)
    assert best == g.level_score and best >= 10 + g.world.lives * 50
    assert arcade.achievements.is_unlocked("first_mission")
    assert json.loads((tmp_data / "high_scores.json").read_text())["levels"]["code_runner"]["1"] == best


def test_game_over_screen_and_retry(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, diff=2)
    g.begin_level()
    for _ in range(g.world.max_lives):
        g.world.px, g.world.py = 30.0, ph.KILL_Y - 1
        engine.step(2, 0.016)
    assert g.state == "gameover"
    txt = engine.screen_text()
    assert "GAME OVER" in txt and "REPLAY" in txt and "ran out of lives" in txt
    assert not arcade.profile.is_level_completed("code_runner", 1)
    g.start_level(1)
    g.begin_level()
    assert g.state == "playing" and g.world.lives == g.world.max_lives and g.level_score == 0


def test_level_progression_unlocks_levels_in_order(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    for level in range(1, 6):
        g.start_level(level)
        g.begin_level()
        assert g.world.level.number == level
        g.world.px = g.world.level.finish_x + 0.1
        engine.step(3, 0.016)
        assert g.state == "results"
    assert arcade.profile.game_progress("code_runner") == 1.0
    assert "code_runner" in arcade.profile.data["completed_games"]
    assert "CERTIFICATE" in engine.screen_text()


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("diff", [0, 1, 2])
def test_every_level_and_difficulty_builds_ticks_and_cleans_up(engine, tmp_data, level, diff):
    arcade, g = _open(engine, tmp_data, diff=diff)
    g.start_level(level)
    g.begin_level()
    engine.held_keys["d"] = 1
    engine.step(80, 0.03)
    engine.held_keys["d"] = 0
    g.pause()
    engine.step(2)
    g.resume()
    arcade.request_menu()
    engine.step(3)
    assert g.state == "closed" and engine.camera.orthographic is False
    left = [e for e in engine.REGISTRY if getattr(e, "parent", None) is g.root]
    assert left == []


def test_restart_from_pause_rebuilds_the_level(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    g.world.px = 40.0
    g.pause()
    g._restart()
    assert g.state == "playing" and g.world.px == pytest.approx(2.0) and not g.paused

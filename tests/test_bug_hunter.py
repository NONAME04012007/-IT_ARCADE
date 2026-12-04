import math
import random
import sys

import pytest

from test_menu_flow import make_arcade


def test_net_geometry_matches_visible_rect(engine):
    from games.bug_hunter.capture_net import NET_HALF_WIDTH, NET_MAX_REACH, NET_NEAR, NetState
    n = NetState()
    assert not n.hits((0, 0), 0, (0, 2))            # idle: nothing is hit
    assert n.trigger() and not n.trigger()           # cannot re-trigger while swinging
    n.update(0.14)                                   # fully expanded -> hold
    assert n.phase == "hold" and abs(n.reach - NET_MAX_REACH) < 1e-6
    assert n.hits((0, 0), 0, (0, 2.0))               # straight ahead
    assert not n.hits((0, 0), 0, (0, -2.0))          # behind
    assert not n.hits((0, 0), 0, (NET_HALF_WIDTH + 1.5, 2.0))
    assert n.hits((0, 0), 90, (2.0, 0))              # facing +x
    assert not n.hits((0, 0), 0, (0, 2), target_height=3.0)   # hopping out of reach
    near, far, half = n.rect()
    assert (near, half) == (NET_NEAR, NET_HALF_WIDTH)
    n.update(0.14); n.update(0.2)
    assert n.phase == "idle" and n.cooldown > 0 and not n.trigger()
    n.update(0.6)
    assert n.trigger()


def test_mission_tracker_rules(engine):
    from games.bug_hunter.missions import LEVELS, MissionTracker, TERMINAL_NEED
    t = MissionTracker(2, 1)
    ev = []
    for _ in range(TERMINAL_NEED):
        ev += t.capture("basic", 0)
    assert "terminal_restored" in ev and t.terminal_progress[0] == TERMINAL_NEED
    assert not t.objectives_done
    t3 = MissionTracker(3, 1)
    drops = sum("fragment_drop" in t3.capture(k) for k in ["hopper"] * 4 + ["armored"] * 2 + ["speed"] * 3)
    assert drops == 3                                  # exactly the required number
    assert t3.quota_done and not t3.objectives_done
    for _ in range(3):
        t3.collect_fragment()
    assert t3.objectives_done and t3.level_complete()
    t = MissionTracker(1, 1)
    assert [t.escape() for _ in range(3)] == [False, False, True]


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_spawner_can_always_finish_level(engine, level):
    from games.bug_hunter.missions import MissionTracker
    rng = random.Random(level)
    t = MissionTracker(level, 1)
    alive, guard = {}, 0
    while not t.quota_done and guard < 1000:
        guard += 1
        k = t.choose_spawn(alive, rng)
        if k:
            alive[k] = alive.get(k, 0) + 1
        elif alive:                     # capture one
            kk = next(iter(alive))
            alive[kk] -= 1
            if not alive[kk]:
                del alive[kk]
            t.capture(kk)
    assert t.quota_done and guard < 1000


def play_level_with_bot(engine, game, seconds=90):
    """Teleport next to the nearest bug, face it, swing: a crude but real playthrough."""
    from ursina import held_keys
    for frame in range(int(seconds / 0.05)):
        if game.state != "playing":
            return
        bugs = [b for b in game.bugs if b.state == "run"]
        if bugs and game.net.cooldown <= 0 and game.net.phase == "idle":
            b = min(bugs, key=lambda b: math.hypot(b.x - game.player.x, b.z - game.player.z))
            ang = math.atan2(b.x - game.player.x, b.z - game.player.z)
            game.player.x, game.player.z = b.x - math.sin(ang) * 1.5, b.z - math.cos(ang) * 1.5
            game.yaw = math.degrees(ang)
            engine.press("space")
        if game.fragments:
            f = game.fragments[0]
            game.player.x, game.player.z = f.x, f.z
        if game.tracker.reactor_phase:
            rx, rz, _, _ = game.sector.reactor
            game.player.x, game.player.z = rx, rz
        engine.step(3, 0.05 / 3)


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_each_level_is_completable_and_saved(engine, tmp_data, level):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY")             # first card = Bug Hunter
    engine.step(2)
    game = arcade.game
    assert game is not None and game.game_id == "bug_hunter"
    # unlock this level for the test
    arcade.profile.data["unlocked_levels"]["bug_hunter"] = level
    game.start_level(level)
    game.begin_level()
    random.seed(5)
    play_level_with_bot(engine, game)
    assert game.state == "results", f"level {level} not finished: {game.state}, {game.tracker.objective_lines()}"
    assert arcade.profile.is_level_completed("bug_hunter", level)
    assert arcade.scores.level_best("bug_hunter", level) >= 50     # includes the 50-point completion bonus
    txt = engine.screen_text()
    assert "MISSION COMPLETE" in txt and "WHAT YOU LEARNED" in txt and "RETURN TO ARCADE" in txt
    if level == 5:
        assert "CYBERCORE RESTORED" in txt


def test_lives_game_over_and_return(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY")
    engine.step(2)
    game = arcade.game
    game.begin_level()
    for _ in range(3):
        game._on_escape(type("B", (), {"cfg": {"label": "Basic Bug"}})())
    assert game.state == "gameover" and "GAME OVER" in engine.screen_text()
    engine.click("RETURN TO ARCADE")
    engine.step(2)
    assert arcade.game is None and "TOTAL SCORE" in engine.screen_text()


def test_game_over_stops_tick_before_destroyed_hud_updates(engine, tmp_data, monkeypatch):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("bug_hunter")
    engine.step(2)
    game = arcade.game
    game.begin_level()
    game.finishing = True
    monkeypatch.setattr(game, "_update_bugs", lambda dt: game.fail_level("test"))
    monkeypatch.setattr(
        game.hud_extra, "update",
        lambda *args: pytest.fail("gameplay HUD updated after the game-over screen"),
    )

    game.tick(0.016)

    assert game.state == "gameover"


def test_pause_menu_and_duplicate_score_guard(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY"); engine.step(2)
    game = arcade.game
    game.begin_level()
    engine.press("escape")
    assert game.paused and "PAUSED" in engine.screen_text()
    for word in ("RESUME", "RESTART", "SETTINGS", "RETURN TO IT ARCADE"):
        assert word in engine.screen_text()
    t = game.time_used
    engine.step(5)
    assert game.time_used == t                       # time frozen while paused
    engine.press("escape")
    assert not game.paused
    # same bug can never score twice
    from games.bug_hunter.enemies import Bug
    b = Bug("basic", (0, 0, 5), 22); b.parent = game.root; b.hit_swing = -1
    game.bugs.append(b)
    game._on_capture(b)
    s = game.level_score
    game._on_capture(b)
    assert game.level_score == s and s == 10

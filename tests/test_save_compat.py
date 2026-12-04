"""Saves written by the original seven-game arcade must load unchanged in the nine-game arcade."""
import json

from test_menu_flow import make_arcade

OLD_GAMES = ["bug_hunter", "phishing_detective", "hardware_hero", "digital_shield", "password_master",
             "packet_delivery", "java_debugger"]


def _write_old_saves(path):
    profile = {
        "version": 1, "name": "ADA", "created": "2026-01-02", "games_played": 58,
        "play_time_seconds": 427.5, "played_games": OLD_GAMES[:3], "completed_games": [],
        "completed_levels": {"bug_hunter": [1, 2], "hardware_hero": [1], "phishing_detective": [1]},
        "unlocked_levels": {"bug_hunter": 3, "hardware_hero": 2, "phishing_detective": 2},
        "difficulty": {g: 1 for g in OLD_GAMES},
        "stats": {"bug_hunter": {"correct": 9, "incorrect": 2, "hints": 1, "runs": 4}},
    }
    scores = {"version": 1, "levels": {"bug_hunter": {"1": 150, "2": 210}, "hardware_hero": {"1": 140},
                                       "phishing_detective": {"1": 425}}}
    ach = {"version": 1, "unlocked": {"first_mission": "2026-01-02 09:01", "quick_thinker": "2026-01-02 09:02"}}
    settings = {"version": 1, "master_volume": 0.3, "music_volume": 0.4, "sfx_volume": 0.5,
                "fullscreen": True, "resolution": [1600, 900], "graphics_quality": "High",
                "camera_sensitivity": 1.5}
    for name, data in (("player_profile.json", profile), ("high_scores.json", scores),
                       ("achievements.json", ach), ("settings.json", settings)):
        (path / name).write_text(json.dumps(data), encoding="utf-8")
    return profile, scores, ach, settings


def test_old_seven_game_saves_load_intact_and_new_games_start_empty(engine, tmp_data):
    profile, scores, ach, settings = _write_old_saves(tmp_data)
    arcade = make_arcade(engine, tmp_data)
    p, s, a, st = arcade.profile, arcade.scores, arcade.achievements, arcade.settings
    assert p.name == "ADA" and p.games_played == 58 and p.data["play_time_seconds"] == 427.5
    assert p.data["completed_levels"]["bug_hunter"] == [1, 2] and p.unlocked_level("bug_hunter") == 3
    assert p.difficulty("java_debugger") == 1
    assert s.level_best("bug_hunter", 2) == 210 and s.game_best("bug_hunter") == 360
    assert s.total_score == 150 + 210 + 140 + 425
    assert a.is_unlocked("first_mission") and a.is_unlocked("quick_thinker")
    assert st.get("fullscreen") is True and st.get("graphics_quality") == "High"
    for gid in ("it_word_rain", "code_runner"):
        assert p.unlocked_level(gid) == 1 and p.game_progress(gid) == 0 and p.difficulty(gid) == 0
        assert s.game_best(gid) == 0
    assert p.data["stats"]["bug_hunter"]["correct"] == 9


def test_playing_a_new_game_keeps_every_old_value(engine, tmp_data):
    _write_old_saves(tmp_data)
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("it_word_rain")
    engine.step(3)
    g = arcade.game
    g.begin_level()
    for _ in range(g.engine.target_count):
        w = g.engine.spawn(x=0.0)
        for ch in w.text:
            g._on_char(ch)
    assert g.state == "results"
    prof = json.loads((tmp_data / "player_profile.json").read_text())
    scores = json.loads((tmp_data / "high_scores.json").read_text())
    ach = json.loads((tmp_data / "achievements.json").read_text())
    assert prof["name"] == "ADA" and prof["completed_levels"]["bug_hunter"] == [1, 2]
    assert prof["completed_levels"]["it_word_rain"] == [1]
    assert scores["levels"]["bug_hunter"] == {"1": 150, "2": 210} and scores["levels"]["it_word_rain"]["1"] > 0
    assert ach["unlocked"]["first_mission"] == "2026-01-02 09:01"
    assert json.loads((tmp_data / "settings.json").read_text())["resolution"] == [1600, 900]
    assert not list(tmp_data.glob("*.corrupt-*"))


def test_corrupt_new_game_entries_are_repaired_without_touching_old_data(engine, tmp_data):
    profile, scores, ach, settings = _write_old_saves(tmp_data)
    scores["levels"]["code_runner"] = {"1": "oops", "9": 5, "2": 70}
    (tmp_data / "high_scores.json").write_text(json.dumps(scores), encoding="utf-8")
    arcade = make_arcade(engine, tmp_data)
    assert arcade.scores.level_best("code_runner", 2) == 70
    assert arcade.scores.level_best("code_runner", 1) == 0
    assert arcade.scores.level_best("bug_hunter", 1) == 150

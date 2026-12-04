"""Engine-free tests: save system, profile, scores, achievements, settings, audio files."""
import json

from config import GAME_IDS
from core.achievement_manager import AchievementManager
from core.audio_manager import generate_all_assets
from core.player_profile import PlayerProfile
from core.save_manager import SaveManager
from core.score_manager import ScoreManager
from core.settings_manager import SettingsManager


def test_missing_files_create_defaults(tmp_path):
    sm = SaveManager(tmp_path)
    p = PlayerProfile(sm)
    assert p.name == "PLAYER" and p.games_played == 0 and p.overall_progress == 0
    assert SettingsManager(sm).get("master_volume") == 0.8


def test_corrupt_file_is_quarantined_not_fatal(tmp_path):
    (tmp_path / "player_profile.json").write_text("{ not json")
    sm = SaveManager(tmp_path)
    p = PlayerProfile(sm)
    assert p.name == "PLAYER"
    assert any(f.name.startswith("player_profile.json.corrupt") for f in tmp_path.iterdir())
    assert sm.warnings


def test_wrong_types_are_repaired(tmp_path):
    (tmp_path / "settings.json").write_text(json.dumps(
        {"master_volume": "loud", "resolution": [5, 5], "graphics_quality": "Ultra", "fullscreen": 7}))
    s = SettingsManager(SaveManager(tmp_path))
    assert s.get("master_volume") == 0.8
    assert s.get("resolution") == [1280, 720]
    assert s.get("graphics_quality") == "Medium"
    assert s.get("fullscreen") is False


def test_progress_survives_restart(tmp_path):
    sm = SaveManager(tmp_path)
    p = PlayerProfile(sm)
    sc = ScoreManager(sm)
    p.set_name("ada")
    p.mark_started("bug_hunter")
    p.complete_level("bug_hunter", 1)
    sc.record_level("bug_hunter", 1, 321)
    p2 = PlayerProfile(SaveManager(tmp_path))
    sc2 = ScoreManager(SaveManager(tmp_path))
    assert p2.name == "ADA"
    assert p2.unlocked_level("bug_hunter") == 2
    assert p2.is_level_completed("bug_hunter", 1)
    assert sc2.total_score == 321 and p2.games_played == 1


def test_scores_only_improve_and_replay_cannot_erase(tmp_path):
    sc = ScoreManager(SaveManager(tmp_path))
    assert sc.record_level("java_debugger", 2, 500) is True
    assert sc.record_level("java_debugger", 2, 100) is False     # worse replay
    assert sc.level_best("java_debugger", 2) == 500
    sc.record_level("java_debugger", 3, 50)
    assert sc.game_best("java_debugger") == 550 and sc.total_score == 550


def test_achievements(tmp_path):
    sm = SaveManager(tmp_path)
    p, a = PlayerProfile(sm), AchievementManager(sm)
    for g in GAME_IDS:
        p.mark_started(g)
    p.complete_level("bug_hunter", 1)
    new = a.evaluate_level_result(p, "bug_hunter", 1, 5, 0, 30, 60, True)
    assert {"first_mission", "quick_thinker", "perfect_performance", "it_explorer"} <= set(new)
    assert not a.is_unlocked("cyber_champion")
    assert a.evaluate_level_result(p, "bug_hunter", 1, 5, 0, 30, 60, True) == []   # no duplicates
    for lv in range(1, 6):
        p.complete_level("java_debugger", lv)
    assert "master_programmer" in a.evaluate_level_result(p, "java_debugger", 5, 1, 2, 999, 10, True)
    # not quick, not perfect
    assert AchievementManager(SaveManager(tmp_path)).is_unlocked("first_mission")


def test_full_campaign_completes_game_and_cyber_champion(tmp_path):
    sm = SaveManager(tmp_path)
    p, a = PlayerProfile(sm), AchievementManager(sm)
    for g in GAME_IDS:
        p.mark_started(g)
        for lv in range(1, 6):
            p.complete_level(g, lv)
    assert p.games_completed == len(GAME_IDS) == 9 and p.overall_progress == 1.0
    assert "cyber_champion" in a.evaluate_level_result(p, "packet_delivery", 5, 3, 0, 5, 1, True)


def test_audio_assets_generated_and_valid():
    import wave
    from config import MUSIC_DIR, SOUNDS_DIR
    generate_all_assets()
    files = list(SOUNDS_DIR.glob("*.wav")) + list(MUSIC_DIR.glob("*.wav"))
    assert len(files) >= 20
    for f in files:
        with wave.open(str(f)) as w:
            assert w.getnframes() > 0

"""IT Word Rain: pure logic (RainEngine) and the game wired into the shared BaseGame flow."""
import pytest

from games.it_word_rain import rain_logic as rl
from games.it_word_rain.words import LEVEL_WORDS, REQUIRED_WORDS, all_words, pool, word_class
from test_menu_flow import make_arcade


# ------------------------------------------------------------------ word bank
def test_word_bank_has_every_required_word_and_five_pools():
    assert set(LEVEL_WORDS) == {1, 2, 3, 4, 5}
    bank = all_words()
    for w in REQUIRED_WORDS:
        assert w.lower() in bank, w


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_each_level_pool_is_large_unique_and_has_all_length_classes(level):
    words = LEVEL_WORDS[level]
    assert len(words) >= 40 and len({w.lower() for w in words}) == len(words)
    for cls in ("short", "medium", "long"):
        assert len(pool(level, cls)) >= 8, (level, cls)
    assert all(w == w.strip() and 2 <= len(w) <= 18 for w in words)


def test_word_class_boundaries():
    assert word_class("RAM") == "short" and word_class("keyboard") == "medium"
    assert word_class("encryption") == "long" and word_class("IP Address") == "long"


# ------------------------------------------------------------------ configuration
def test_difficulty_scaling_is_monotonic():
    for level in range(1, 6):
        c = [rl.level_config(level, d) for d in range(3)]
        assert c[0]["speed"] < c[1]["speed"] < c[2]["speed"]
        assert c[0]["max_active"] < c[1]["max_active"] < c[2]["max_active"]
        assert c[0]["interval"] > c[1]["interval"] > c[2]["interval"]
        assert c[0]["lives"] > c[1]["lives"] > c[2]["lives"]
    for d in range(3):
        cfgs = [rl.level_config(l, d) for l in range(1, 6)]
        assert [c["speed"] for c in cfgs] == sorted(c["speed"] for c in cfgs)
        assert [c["target"] for c in cfgs] == sorted(c["target"] for c in cfgs)


def test_beginner_uses_short_words_and_expert_long_words():
    short_share = {}
    for d in (0, 2):
        e = rl.RainEngine(4, d, seed=3)
        picks = []
        for _ in range(60):
            e.words = []
            picks.append(word_class(e._choose_text()))
        short_share[d] = picks.count("short") / len(picks)
        if d == 2:
            assert picks.count("short") == 0
    assert short_share[0] > 0.6


# ------------------------------------------------------------------ spawning / falling
def test_spawn_positions_are_inside_the_field_and_random():
    e = rl.RainEngine(2, 1, seed=5)
    xs = []
    for _ in range(40):
        e.words = []
        w = e.spawn()
        assert w.y == rl.Y_TOP
        assert -rl.X_LIMIT <= w.x - w.half_w and w.x + w.half_w <= rl.X_LIMIT + 1e-9
        xs.append(round(w.x, 3))
    assert len(set(xs)) > 20


def test_no_duplicate_active_words_and_low_repetition():
    e = rl.RainEngine(1, 1, seed=9)
    seen = []
    for _ in range(30):
        e.words = []
        seen.append(e.spawn().key)
    assert all(seen[i] not in seen[max(0, i - 8):i] for i in range(len(seen)))
    e = rl.RainEngine(1, 1, seed=9)
    e.words = []
    for _ in range(5):
        e.spawn()
    keys = [w.key for w in e.words]
    assert len(keys) == len(set(keys))


def test_tick_spawns_up_to_max_active_and_only_needed_words():
    e = rl.RainEngine(1, 0, seed=1)
    for _ in range(400):
        e.tick(0.05)
        assert len(e.words) <= e.cfg["max_active"]
        assert e.completed + len(e.words) <= e.target_count
        if e.finished:
            break


def test_words_fall_at_the_configured_speed():
    e = rl.RainEngine(1, 1, seed=1)
    w = e.spawn("laptop", x=0.0)
    y0 = w.y
    e.tick(0.5)
    assert w.y == pytest.approx(y0 - e.current_speed() * 0.5, rel=1e-6)
    assert rl.level_config(1, 1)["speed"] == pytest.approx(rl.SPEED_BASE[1])


def test_speed_ramps_up_while_the_level_is_completed():
    e = rl.RainEngine(1, 0, seed=1)
    base = e.current_speed()
    e.completed = e.target_count // 2
    assert base < e.current_speed() <= base * (1 + rl.SPEED_RAMP)


# ------------------------------------------------------------------ typing
def _engine(word="python", level=3, diff=1):
    e = rl.RainEngine(level, diff, seed=1)
    e.spawn_timer = 99
    e.words = []
    w = e.spawn(word, x=0.0)
    return e, w


def test_correct_word_is_completed_and_removed_immediately():
    e, w = _engine("python")
    for ch in "pytho":
        assert e.type_char(ch)[0][0] == "key"
    assert e.target is w and e.buffer == "pytho"
    ev = e.type_char("n")
    assert ev[0][0] == "complete" and not w.alive and e.words == []
    assert e.completed == 1 and e.buffer == "" and e.target is None


def test_matching_ignores_case_and_supports_multiword_terms():
    e, w = _engine("IP Address", level=4)
    for ch in "IP ADDRESS":
        e.type_char(ch)
    assert e.completed == 1 and e.keys_wrong == 0


def test_wrong_key_counts_against_accuracy_but_keeps_progress():
    e, w = _engine("loop")
    e.type_char("l")
    ev = e.type_char("x")
    assert ev == [("wrong", "x")]
    assert e.buffer == "l" and e.keys_wrong == 1 and e.keys_total == 2
    assert e.accuracy() == pytest.approx(50.0)
    e.backspace()
    assert e.buffer == "" and e.target is None
    assert e.keys_total == 2                      # backspace is not a keystroke


def test_lowest_matching_word_is_locked_first():
    e = rl.RainEngine(3, 1, seed=1)
    e.spawn_timer = 99
    e.words = []
    high = e.spawn("string", x=-0.5)
    low = e.spawn("stack", x=0.5)
    low.y = 0.0
    e.type_char("s")
    assert e.target is low
    e.type_char("t")
    e.type_char("r")
    assert e.target is high                         # "str" only matches the other word


def test_non_printable_and_leading_space_are_ignored():
    e, _ = _engine("loop")
    for ch in ("\n", "\t", "", "ab", "\x7f", " "):
        assert e.type_char(ch) == []
    assert e.keys_total == 0 and e.buffer == ""


def test_a_word_can_never_be_scored_twice():
    e, w = _engine("loop")
    for ch in "loop":
        e.type_char(ch)
    score, completed = e.score, e.completed
    ev = []
    e._complete(w, ev)
    assert ev == [] and e.score == score and e.completed == completed
    e.type_char("l")
    assert e.completed == completed


# ------------------------------------------------------------------ scoring
def test_longer_and_harder_words_are_worth_more():
    assert rl.word_points("loop", 1) < rl.word_points("database", 1) < rl.word_points("authentication", 1)
    assert rl.word_points("Operating System", 1) == round((15 * 10 + 40) * 1.25)
    assert rl.word_points("RAM", 0) == 30
    assert rl.word_points("RAM", 0) < rl.word_points("RAM", 1) < rl.word_points("RAM", 2)


def test_early_clear_bonus_and_final_points():
    e, w = _engine("loop", diff=0)
    for ch in "loop":
        e.type_char(ch)
    assert e.score == 40 + round(40 * rl.EARLY_BONUS_MAX)          # still at the very top
    e2, w2 = _engine("loop", diff=0)
    w2.y = rl.Y_BOTTOM
    for ch in "loop":
        e2.type_char(ch)
    assert e2.score == 40                                           # cleared at the last moment


def test_accuracy_and_wpm_formulas():
    e, w = _engine("python")
    assert e.accuracy() == 100.0 and e.wpm() == 0.0
    for ch in "python":
        e.type_char(ch)
    e.type_char("q")                                                # nothing matches: wrong key
    assert e.keys_total == 7 and e.accuracy() == pytest.approx(600 / 7)
    e.elapsed = 12.0                                                # 6 chars / 5 per word / 0.2 min
    assert e.wpm() == pytest.approx(6 / 5 / 0.2)


# ------------------------------------------------------------------ misses, lives, completion
def test_missed_word_costs_a_life_and_resets_typing():
    e, w = _engine("python")
    e.type_char("p")
    w.y = rl.Y_BOTTOM + 0.001
    lives = e.lives
    ev = e.tick(1.0)
    assert ("miss", w) in ev and e.lives == lives - 1 and e.missed == 1
    assert e.buffer == "" and e.target is None and not w.alive


def test_losing_all_lives_ends_the_level():
    e = rl.RainEngine(1, 2, seed=1)
    e.spawn_timer = 99
    for _ in range(e.cfg["lives"]):
        w = e.spawn(x=0.0)
        w.y = rl.Y_BOTTOM + 0.001
        ev = e.tick(0.5)
    assert e.finished and e.outcome == "lost" and e.lives == 0
    assert ("lost",) in ev
    assert e.tick(1.0) == [] and e.type_char("a") == []


def test_completing_the_target_wins_and_bonus_rewards_lives_and_accuracy():
    e = rl.RainEngine(1, 0, seed=2)
    e.spawn_timer = 99
    for _ in range(e.target_count):
        w = e.spawn(x=0.0)
        for ch in w.text:
            e.type_char(ch)
    assert e.finished and e.outcome == "won" and e.completed == e.target_count
    assert e.completion_bonus() == e.lives * rl.LIFE_BONUS + rl.ACCURACY_BONUS
    e.keys_correct = 1
    e.keys_total = 10
    assert e.completion_bonus() == e.lives * rl.LIFE_BONUS


def test_five_levels_have_their_own_targets_and_pools():
    targets = [rl.level_config(l, 1)["target"] for l in range(1, 6)]
    assert targets == sorted(targets) and len(set(targets)) == 5
    assert len({tuple(LEVEL_WORDS[l]) for l in range(1, 6)}) == 5


# ------------------------------------------------------------------ the game inside the arcade
class StubCapture:
    def __init__(self):
        self.active = False
        self.starts = self.stops = 0

    def start(self, cb):
        self.active, self.cb = True, cb
        self.starts += 1

    def stop(self):
        self.active = False
        self.stops += 1


def _open(engine, tmp_data, diff=0):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("it_word_rain")
    engine.step(3)
    g = arcade.game
    g.capture = StubCapture()
    g.difficulty = diff
    return arcade, g


def _type_word(engine, g, w):
    for ch in w.text:
        g._on_char(ch)


def test_game_has_five_levels_and_info():
    from games.it_word_rain.main import ItWordRainGame
    info = ItWordRainGame.INFO
    assert info["id"] == "it_word_rain" and info["number"] == 8 and len(info["levels"]) == 5
    assert [l["name"] for l in info["levels"]] == ["Computer Basics", "Hardware Challenge",
                                                   "Software and Programming",
                                                   "Networking and Cybersecurity", "IT Expert Challenge"]


def test_hud_shows_required_information(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.start_level(2)
    g.begin_level()
    engine.step(30, 0.05)
    txt = engine.screen_text()
    for part in ("SCORE", "L2", "Hardware Challenge", "Beginner", "Words", "Missed", "Accuracy",
                 "WPM", "LIVES", "TYPE:"):
        assert part in txt, part
    assert ":" in txt                                  # timer mm:ss
    assert g.capture.active


def test_typing_frame_does_not_overlap_play_field_frame(engine, tmp_data):
    from core.ui_manager import Z_BORDER

    _, g = _open(engine, tmp_data)
    g.begin_level()
    play_frame = next(child for child in g.play_ui.children
                      if child.model == "quad" and child.z == Z_BORDER and child.scale.x > 1.7)
    play_bottom = play_frame.y - play_frame.scale.y / 2
    typing_top = g.type_border.y + g.type_border.scale.y / 2

    assert play_bottom > typing_top

    msg_border = next(child for child in g.hud["msg_frame"].children
                      if child.model == "quad" and child.z == Z_BORDER and child.scale.x > 1.5)
    type_label = next(child for child in g.play_ui.children if getattr(child, "text", None) == "TYPE:")
    g.type_text.text = "BUFFER"
    g.type_info.text = "2 / 10"
    type_labels = (type_label, g.type_text, g.type_info)
    assert all(label.y + 0.0125 * label.scale.y < msg_border.y + msg_border.scale.y / 2
               for label in type_labels)


def test_typing_in_game_scores_and_updates_progress(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.step(40, 0.05)
    w = min(g.engine.words, key=lambda x: x.y)
    g._on_char(w.text[0])
    engine.step(1, 0.016)
    assert "1 / " in engine.screen_text() and g.engine.target is w
    for ch in w.text[1:]:
        g._on_char(ch)
    assert g.engine.completed == 1 and g.level_score == g.engine.score > 0
    assert g.level_correct == 1
    assert w.id not in g.sprites


def test_keyboard_fallback_when_keystroke_capture_is_unavailable(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.step(40, 0.05)
    w = g.engine.words[0]
    g.capture.active = False
    for ch in w.text:
        engine.press("space" if ch == " " else ch)
    assert g.engine.completed == 1
    g.capture.active = True                      # real capture: key names must NOT be counted twice
    w2 = g.engine.words[0] if g.engine.words else g.engine.spawn("loop", x=0.0)
    before = g.engine.keys_total
    engine.press(w2.text[0])
    assert g.engine.keys_total == before


def test_backspace_edits_the_typed_text(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.step(40, 0.05)
    w = g.engine.words[0]
    g._on_char(w.text[0])
    engine.press("backspace")
    assert g.engine.buffer == ""


def test_capture_stops_on_pause_resume_restarts_it(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    assert g.capture.active
    g.pause()
    assert not g.capture.active
    g._on_char("a")                                  # ignored while paused
    assert g.engine.keys_total == 0
    g.resume()
    assert g.capture.active
    engine.step(5)


def test_capture_stops_when_level_ends_on_restart_and_on_exit(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    for _ in range(g.engine.target_count):
        w = g.engine.spawn(x=0.0)
        _type_word(engine, g, w)
    assert g.state == "results" and not g.capture.active
    g.begin_level()
    assert g.capture.active
    g.pause()
    g._restart()
    assert g.capture.active and not g.paused
    arcade.request_menu()
    engine.step(3)
    assert g.state == "closed" and not g.capture.active


def test_words_do_not_move_while_paused(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.begin_level()
    engine.step(40, 0.05)
    ys = [w.y for w in g.engine.words]
    g.pause()
    engine.step(30, 0.05)
    assert [w.y for w in g.engine.words] == ys
    g.resume()


def test_missing_words_costs_lives_and_game_over_screen(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, diff=2)
    g.begin_level()
    for _ in range(300):
        engine.step(1, 0.1)
        if g.state != "playing":
            break
    assert g.state == "gameover" and not g.capture.active
    txt = engine.screen_text()
    assert "GAME OVER" in txt and "WORDS MISSED" in txt and "REPLAY" in txt
    assert not arcade.profile.is_level_completed("it_word_rain", 1)
    assert arcade.scores.level_best("it_word_rain", 1) == 0


def test_results_screen_profile_scores_and_achievements(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    g.start_level(1)
    g.begin_level()
    for _ in range(g.engine.target_count):
        w = g.engine.spawn(x=0.0)
        _type_word(engine, g, w)
    assert g.state == "results"
    txt = engine.screen_text()
    for part in ("MISSION COMPLETE", "FINAL SCORE", "BEST SCORE", "WORDS COMPLETED", "WORDS MISSED",
                 "TYPING ACCURACY", "WORDS PER MINUTE", "LIVES LEFT"):
        assert part in txt, part
    assert arcade.profile.is_level_completed("it_word_rain", 1)
    assert arcade.profile.unlocked_level("it_word_rain") == 2
    assert arcade.scores.level_best("it_word_rain", 1) == g.level_score > 0
    assert arcade.achievements.is_unlocked("first_mission")
    assert arcade.achievements.is_unlocked("perfect_performance")
    st = arcade.profile.data["stats"]["it_word_rain"]
    assert st["correct"] == g.engine.target_count and st["incorrect"] == 0
    # saved to disk
    import json
    assert json.loads((tmp_data / "high_scores.json").read_text())["levels"]["it_word_rain"]["1"] == g.level_score


def test_best_score_only_improves(engine, tmp_data):
    arcade, g = _open(engine, tmp_data)
    for diff, expect_better in ((1, True), (0, False)):
        g.difficulty = diff
        g.start_level(1)
        g.begin_level()
        for _ in range(g.engine.target_count):
            _type_word(engine, g, g.engine.spawn(x=0.0))
    assert arcade.scores.level_best("it_word_rain", 1) >= g.level_score


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
@pytest.mark.parametrize("diff", [0, 1, 2])
def test_every_level_and_difficulty_builds_ticks_and_cleans_up(engine, tmp_data, level, diff):
    arcade, g = _open(engine, tmp_data, diff=diff)
    g.start_level(level)
    g.begin_level()
    engine.step(60, 0.05)
    assert g.engine.level == level and g.engine.difficulty == diff
    arcade.request_menu()
    engine.step(3)
    assert g.state == "closed"

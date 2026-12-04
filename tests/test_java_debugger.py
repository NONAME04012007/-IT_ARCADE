import os
import time

import pytest

os.environ["IT_ARCADE_ALLOW_ROOT_JAVA"] = "1"

from test_menu_flow import make_arcade

from config import ASSETS_DIR, MONO_FONT
from games.java_debugger.challenges import LEVELS
from games.java_debugger.code_editor import EditorBuffer, tokenize
from games.java_debugger.debugger import JavaRunner, clean_stderr, scan

ALL = [c for cs in LEVELS.values() for c in cs]
RUNNER = JavaRunner()
needs_jdk = pytest.mark.skipif(not RUNNER.has_jdk, reason="no JDK installed")


def test_monospace_font_resolves_from_asset_folder():
    assert (ASSETS_DIR / MONO_FONT).is_file()


def test_challenge_counts():
    assert [len(LEVELS[i]) for i in range(1, 6)] == [5, 5, 5, 5, 2]
    assert len({c["id"] for c in ALL}) == len(ALL)
    for c in ALL:
        assert len(c["hints"]) == 3 and c["explain"] and c["need"]


@needs_jdk
@pytest.mark.parametrize("c", ALL, ids=lambda c: c["id"])
def test_solution_passes_and_bug_fails_with_real_java(c):
    good = RUNNER.check(c["solution"], c["expected"])
    assert good.passed and good.status == "ok", (good.status, good.message, good.stdout)
    bad = RUNNER.check(c["code"], c["expected"])
    assert not bad.passed and bad.status in ("compile_error", "runtime_error", "wrong_output")


@pytest.mark.parametrize("c", ALL, ids=lambda c: c["id"])
def test_fallback_accepts_solution_and_rejects_bug(c):
    r = JavaRunner()
    r.java = None                                   # force fallback
    assert r.check(c["solution"], c["expected"], c["need"], c["ban"]).passed
    assert not r.check(c["code"], c["expected"], c["need"], c["ban"]).passed


@needs_jdk
def test_timeout_and_output_cap():
    loop = "public class Main { public static void main(String[] a){ while(true){} } }"
    assert RUNNER.check(loop, "").status == "timeout"
    spam = 'public class Main { public static void main(String[] a){ for(int i=0;i<200000;i++) System.out.println("xxxxxxxxxx"); } }'
    r = RUNNER.check(spam, "")
    assert len(r.stdout) <= 4000 and r.status == "wrong_output"


@pytest.mark.parametrize("code,name", [
    ('Runtime.getRuntime().exec("ls");', "Runtime"), ("System.exit(0);", "System.exit"),
    ('new java.io.File("x");', "java.io"), ("new ProcessBuilder();", "ProcessBuilder"),
    ("Class.forName(\"x\");", "reflection"), ("new Thread();", "Thread")])
def test_denylist_blocks(code, name):
    assert name in scan("public class Main { void f(){ " + code + " } }")
    r = JavaRunner().check("public class Main { void f(){ " + code + " } }", "")
    assert r.status == "blocked"


def test_scan_ignores_strings_and_comments():
    assert scan('System.out.println("Runtime and Thread");') == []
    assert scan("// Runtime\nint x = 1;") == []


def test_root_guard(monkeypatch):
    if not hasattr(os, "geteuid"):
        pytest.skip("posix only")
    monkeypatch.setattr(os, "geteuid", lambda: 0)
    monkeypatch.delenv("IT_ARCADE_ALLOW_ROOT_JAVA", raising=False)
    r = JavaRunner()
    assert not r.real_execution_allowed() and "FALLBACK" in r.mode_label()


def test_clean_stderr():
    assert clean_stderr("Picked up JAVA_TOOL_OPTIONS: -x\nreal error") == "real error"


def test_editor_and_tokenizer():
    b = EditorBuffer("int x = 1;")
    b.end()
    b.insert("0")
    assert b.lines[0] == "int x = 1;0"
    b.newline()
    assert b.row == 1
    b.backspace()
    assert b.row == 0 and b.col == 11
    b.home(); b.key("delete")
    assert b.lines[0].startswith("nt")
    b2 = EditorBuffer("if (a) {")
    b2.end(); b2.newline()
    assert b2.lines[1] == "    "                      # auto indent after {
    kinds = dict((t, k) for t, k in tokenize('String s = "hi"; // c'))
    assert kinds["String"] == "keyword" and kinds['"hi"'] == "string" and kinds["// c"] == "comment"
    assert "".join(t for t, _ in tokenize('a "x" 12 //y')) == 'a "x" 12 //y'


def test_clicking_code_places_cursor_for_typing(engine):
    from ursina import Entity
    from games.java_debugger.code_editor import CodeView

    buf = EditorBuffer("first\nsecond")
    view = CodeView(Entity(), -0.8, 0.24, scale=0.58)
    char_width = view.char_width
    line_height = view.LINE_H * view.scale / 0.62

    view.place_cursor(buf, view.x + char_width * 3, view.y - line_height)
    buf.insert("X")

    assert buf.row == 1 and buf.col == 4
    assert buf.lines == ["first", "secXond"]


def test_clicking_inside_quoted_spaces_places_cursor_exactly(engine):
    from ursina import Entity
    from games.java_debugger.code_editor import CodeView

    line = 'String value = "  ";'
    buf = EditorBuffer(line)
    view = CodeView(Entity(), -0.8, 0.24, scale=0.58)
    insert_at = line.index('"') + 2

    view.place_cursor(buf, view.x + (insert_at + 0.2) * view.char_width, view.y)
    buf.insert("X")

    assert buf.col == insert_at + 1
    assert buf.lines[0] == 'String value = " X ";'


def test_points(engine):
    from games.java_debugger.main import points_for
    assert [points_for(n, 0) for n in (1, 2, 3, 6)] == [100, 75, 50, 50] and points_for(1, 1) == 25


def _open(engine, tmp_data, level, diff=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("java_debugger")
    engine.step(2)
    g = arcade.game
    g.difficulty = diff
    g.start_level(level)
    g.begin_level()
    return arcade, g


def test_code_editor_text_is_enlarged_and_fits_longest_challenge(engine, tmp_data):
    _, game = _open(engine, tmp_data, 5)
    view = game.view
    max_lines = max(len(ch["code"].splitlines()) for ch in game.challenges)
    line_height = view.LINE_H * view.scale / 0.62

    assert view.scale >= 0.55
    assert view.y - (max_lines - 1) * line_height >= -0.20


def test_challenge_screen_shows_target_and_edit_instructions(engine, tmp_data):
    _, game = _open(engine, tmp_data, 1)

    assert "CHALLENGE 1/5" in engine.screen_text()
    assert "TARGET OUTPUT:" in game.out_label.text
    assert "Hello, Java!" in game.out_label.text
    assert "Click code to place cursor" in game.out_label.text
    assert "then press RUN" in game.out_label.text


def test_challenge_frames_have_clearance(engine, tmp_data):
    from core.ui_manager import Z_BORDER

    _, game = _open(engine, tmp_data, 1)
    frames = [child for child in game.challenge_ui.children
              if child.model == "quad" and child.z == Z_BORDER and child.scale.x > 0.5]
    header, code, output = frames[:3]
    button_frames = [child for child in game.challenge_ui.children
                     if child.model == "quad" and child.z == Z_BORDER and 0.15 < child.scale.x < 0.5]

    header_bottom = header.y - header.scale.y / 2
    content_top = max(code.y + code.scale.y / 2, output.y + output.scale.y / 2)
    code_right = code.x + code.scale.x / 2
    output_left = output.x - output.scale.x / 2
    content_bottom = min(code.y - code.scale.y / 2, output.y - output.scale.y / 2)
    buttons_top = max(frame.y + frame.scale.y / 2 for frame in button_frames)

    assert header_bottom > content_top
    assert output_left > code_right
    assert content_bottom > buttons_top


def test_give_up_button_is_replaced_by_aligned_next_button(engine, tmp_data, monkeypatch):
    from ursina import Entity
    from core.ui_manager import button

    _, game = _open(engine, tmp_data, 1)
    game.giveup_container = Entity(parent=game.challenge_ui)
    game.giveup_btn = button(game.giveup_container, "GIVE UP", -0.01, -0.235, 0.16, 0.045)
    giveup_container = game.giveup_container
    monkeypatch.setattr(game.fx, "burst", lambda *args: None)

    game._resolve()

    assert giveup_container.destroyed
    assert game.giveup_btn is None
    assert game.next_btn[0].position.x == -0.01
    assert game.next_btn[0].position.y == game.hint_btn[0].position.y


def test_returning_to_arcade_removes_java_game_scoreboard(engine, tmp_data):
    arcade, game = _open(engine, tmp_data, 1)
    assert "SCORE 0" in engine.screen_text()

    game.return_to_arcade()
    engine.step(2)

    assert arcade.game is None
    assert "TOTAL SCORE" in engine.screen_text()
    assert "SCORE 0" not in engine.screen_text()


def _run_and_wait(engine, g):
    g.run_code()
    for _ in range(400):
        engine.step(1, 0.05)
        if not g.running:
            return
        time.sleep(0.05)
    raise AssertionError("runner did not finish")


@needs_jdk
@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_perfect_playthrough_real_java(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level)
    n = len(g.challenges)
    for _ in range(n):
        g.buf.set_text(g.ch["solution"])
        _run_and_wait(engine, g)
        assert g.resolved
        g._next()
    assert g.state == "results"
    assert arcade.scores.level_best("java_debugger", level) == 100 * n + 100
    assert arcade.profile.is_level_completed("java_debugger", level)


@needs_jdk
def test_failed_runs_reduce_points_and_give_up(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    _run_and_wait(engine, g)                         # buggy code: attempt 1 fails
    assert not g.resolved and g.attempts == 1 and g.error_line == 3
    assert "COMPILE ERROR" in engine.screen_text()
    g.give_up()
    assert not g.resolved                            # too early
    _run_and_wait(engine, g); _run_and_wait(engine, g)
    assert g.giveup_btn is not None
    g.buf.set_text(g.ch["solution"])
    _run_and_wait(engine, g)                         # 4th run solves -> 50 points
    assert g.level_score == 50


@needs_jdk
def test_hint_lowers_points_and_removes_bonus(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    g.hint()
    assert g.level_hints == 1 and g.hints_here == 1
    for i in range(len(g.challenges)):
        g.buf.set_text(g.ch["solution"])
        _run_and_wait(engine, g)
        g._next()
    assert arcade.scores.level_best("java_debugger", 1) == 25 + 400   # no no-hint bonus


@needs_jdk
def test_give_up_gives_no_points_and_no_bonus(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    for _ in range(3):
        _run_and_wait(engine, g)
    g.give_up()
    assert g.resolved and g.level_score == 0 and g.buf.text == g.ch["solution"]


def test_blocked_code_does_not_count_as_attempt(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    g.buf.set_text("public class Main { public static void main(String[] a){ System.exit(1); } }")
    _run_and_wait(engine, g)
    assert g.attempts == 0 and "Blocked" in engine.screen_text()


def test_fallback_mode_playthrough(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 2)
    g.runner.java = None
    for _ in range(len(g.challenges)):
        g.buf.set_text(g.ch["solution"])
        _run_and_wait(engine, g)
        assert g.resolved
        g._next()
    assert g.state == "results"


def test_typing_and_keys(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    g.buf.row, g.buf.col = 0, 0
    g._on_char("/")
    assert g.buf.lines[0].startswith("/public")
    g.handle_key("backspace")
    assert g.buf.lines[0].startswith("public")
    g.paused = True
    g._on_char("z")
    assert "z" not in g.buf.lines[0]

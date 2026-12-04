import importlib

import pytest

from test_menu_flow import make_arcade


def _assert_game_buttons_do_not_overlap(engine):
    buttons = [
        b for b in engine.BUTTONS
        if not b.destroyed and b.name == "button" and (len(b.color) < 4 or b.color[3] > 0)
    ]
    for i, left in enumerate(buttons):
        for right in buttons[i + 1:]:
            if left.parent is not right.parent:
                continue
            x_overlap = abs(left.position.x - right.position.x) < (
                left.scale.x + right.scale.x
            ) / 2 + 0.006
            y_overlap = abs(left.position.y - right.position.y) < (
                left.scale.y + right.scale.y
            ) / 2 + 0.006
            assert not (x_overlap and y_overlap), (left, right)


def test_registry_imports_every_game(engine):
    import config
    assert len(config.GAME_REGISTRY) == 9 and len(set(config.GAME_IDS)) == 9
    assert config.GAME_IDS[-2:] == ["it_word_rain", "code_runner"]
    assert sorted(m["number"] for m in config.GAME_CARDS.values()) == list(range(1, 10))
    assert set(config.GAME_CARDS) == set(config.GAME_IDS)
    for gid, module, cls in config.GAME_REGISTRY:
        game_cls = getattr(importlib.import_module(module), cls)
        assert game_cls.INFO["id"] == gid
        assert len(game_cls.INFO["levels"]) == config.LEVELS_PER_GAME
        for key in ("story", "characters", "objective", "controls", "rules", "ending"):
            assert game_cls.INFO[key]


@pytest.mark.parametrize("gid", __import__("config").GAME_IDS)
def test_every_game_has_top_left_menu_button(engine, tmp_data, gid):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game(gid)
    engine.step(2)
    game = arcade.game
    game.start_level(1)
    game.begin_level()

    menu_label = next(t for t in engine.all_texts()
                      if str(t.text) == "MENU" and t.parent is game.screen)
    menu_button = next(b for b in engine.BUTTONS
                       if b.parent is game.screen and b.x == menu_label.x and b.y == menu_label.y)
    assert menu_button.x < -0.6 and menu_button.y > 0.4

    engine.click("MENU")
    engine.step(2)
    assert arcade.game is None and arcade.menu is not None


@pytest.mark.parametrize(("gid", "expected_lives"), (
    ("bug_hunter", (3, 3, 3)),
    ("it_word_rain", (5, 4, 3)),
    ("code_runner", (5, 4, 3)),
))
@pytest.mark.parametrize("difficulty", range(3))
def test_life_games_use_rotating_heart_models(engine, tmp_data, gid, expected_lives, difficulty):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game(gid)
    engine.step(2)
    game = arcade.game
    game.difficulty = difficulty
    game.start_level(1)
    game.begin_level()

    def descendants(parent):
        for child in parent.children:
            yield child
            yield from descendants(child)

    hearts = [entity for entity in descendants(game.screen) if type(entity).__name__ == "HeartIcon"]
    lives = expected_lives[difficulty]
    if gid == "bug_hunter":
        game.tracker.lives -= 1
        game.hud_extra.update(game.tracker, game.net)
    elif gid == "it_word_rain":
        game.engine.lives -= 1
        game._update_hud()
    else:
        game.world.lives -= 1
        game._update_hud()

    assert len(hearts) == lives
    assert all(isinstance(heart.model, engine.Mesh) for heart in hearts)
    assert sum(heart.alive for heart in hearts) == lives - 1


def test_heart_model_rotates_a_full_turn(engine):
    from core.ui_manager import HeartIcon

    heart = HeartIcon(engine.Entity(), 0, 0)
    engine.step(1, dt=1)
    assert heart.rotation_y == pytest.approx(120)
    engine.step(2, dt=1)
    assert heart.rotation_y == pytest.approx(0)


@pytest.mark.parametrize("gid", __import__("config").GAME_IDS)
@pytest.mark.parametrize("diff", [0, 1, 2])
def test_every_game_every_level_starts_and_runs(engine, tmp_data, gid, diff):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game(gid)
    engine.step(3)
    g = arcade.game
    g.difficulty = diff
    for level in range(1, 6):
        g.start_level(level)
        g.begin_level()
        _assert_game_buttons_do_not_overlap(engine)
        engine.step(40, 0.05)
        assert g.state in ("playing", "results", "gameover")
        g.pause(); engine.step(2); g.resume()
    arcade.request_menu()
    engine.step(3)


def test_completing_level_with_popup_does_not_update_destroyed_entities(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("bug_hunter")
    engine.step(3)
    game = arcade.game
    game.begin_level()
    game.popup("POINTS")

    game.complete_level(bonus=50)
    assert game.state == "results"
    assert game._popups == []
    engine.step(2)
    assert not engine.application.quit_called


def test_every_game_has_music_emblem_and_unique_number(engine):
    import config
    from core.audio_manager import MUSIC_THEMES
    from core.emblems import _BUILDERS
    for gid in config.GAME_IDS:
        assert gid in MUSIC_THEMES and gid in _BUILDERS
    numbers = [__import__("importlib").import_module(m).__dict__[c].INFO["number"]
               for _, m, c in config.GAME_REGISTRY]
    assert numbers == list(range(1, 10))


def test_launcher_loads_all_nine_games(engine, tmp_data):
    import config
    arcade = make_arcade(engine, tmp_data)
    for gid in config.GAME_IDS:
        game = arcade.launcher.launch(gid)
        assert game is not None and game.game_id == gid
        game.shutdown()


def test_orthographic_camera_never_leaks_out_of_code_runner(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("code_runner")
    engine.step(3)
    g = arcade.game
    g.begin_level()
    assert engine.camera.orthographic is True
    arcade.request_menu()
    engine.step(3)
    assert engine.camera.orthographic is False and engine.camera.fov == 90

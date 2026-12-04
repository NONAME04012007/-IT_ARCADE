"""Smoke test of the main menu + shared game flow using the headless engine stand-in."""
import sys
import types


def make_arcade(engine, tmp_data):
    for m in [m for m in sys.modules if m.startswith("core.") and m not in ("core.audio_manager",)]:
        del sys.modules[m]
    from core.arcade_manager import ArcadeManager
    return ArcadeManager()


def test_menu_shows_nine_cards_and_profile(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.step(2)
    txt = engine.screen_text()
    for title in ("BUG HUNTER", "PHISHING DETECTIVE", "HARDWARE HERO", "DIGITAL SHIELD",
                  "PASSWORD MASTER", "PACKET DELIVERY", "JAVA DEBUGGER", "IT WORD RAIN", "CODE RUNNER"):
        assert title in txt
    assert "PLAY." in txt and "TOTAL SCORE" in txt and "OVERALL PROGRESS" in txt
    assert txt.count("BEST ") >= 9 and "Completed 0/9" in txt


def test_settings_and_achievements_screens(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("SETTINGS")
    assert "MASTER VOLUME" in engine.screen_text()
    engine.click("BACK")
    engine.click("ACHIEVEMENTS")
    assert "Cyber Champion" in engine.screen_text()


def test_rename_persists(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("RENAME")
    for ch in "zed":
        arcade.menu._on_char(ch)
    engine.press("enter")
    assert arcade.profile.name == "ZED"
    assert "ZED" in engine.screen_text()


def test_game_open_does_not_cover_ui_with_black_quad(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY")
    engine.step(2)

    assert arcade.game is not None
    assert "TITLE SCREEN" in engine.screen_text()
    assert "TOTAL SCORE" not in engine.screen_text()
    assert arcade.menu is None
    assert arcade.game.info["title"] in engine.screen_text()

    return_button = next(b for b in engine.BUTTONS if b.parent is arcade.game.screen and b.x == 0.62)
    assert return_button.y == 0.27
    nav_buttons = [b for b in engine.BUTTONS if b.parent is arcade.game.screen and b.y == -0.4]
    assert len(nav_buttons) == 2 and all(b.color[3] > 0 for b in nav_buttons)
    assert all(any(child.model == "quad" and child.x == b.x and child.y == b.y and child.z == 0.3
                   for child in arcade.game.screen.children) for b in nav_buttons)
    assert not any(child.model == "quad" and child.z <= -0.9
                   for child in engine.camera.ui.children)


def test_message_box_only_shows_while_a_message_is_active(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("bug_hunter")
    engine.step(2)
    game = arcade.game
    game.start_level(1)
    game.begin_level()

    message_frame = game.hud["msg_frame"]
    assert not message_frame.enabled
    game.say("Temporary message", seconds=1)
    assert message_frame.enabled

    game.msg_timer = 0.01
    engine.step(1, dt=0.02)
    assert not message_frame.enabled
    assert game.hud["msg"].text == ""


def test_ui_color_helper_preserves_alpha(engine):
    from core.ui_manager import col

    color = col("#000000", 0.0)
    assert color[0:3] == (0.0, 0.0, 0.0)
    assert color[3] == 0.0


def test_destroyed_button_ignores_stale_hover_events(engine):
    from core.ui_manager import button

    parent = engine.Entity()
    b, _ = button(parent, "TEST", 0, 0)
    engine.destroy(parent)

    def unexpected_animation(*args, **kwargs):
        raise AssertionError("destroyed buttons must not start animations")

    b.animate_scale = unexpected_animation
    b.on_mouse_enter()
    b.on_mouse_exit()


def test_skipping_intro_clears_active_text_reveal(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY")
    engine.step(2)
    game = arcade.game

    game.show_intro_page(1)
    assert game._reveal_text is not None
    game.show_launch_screen()

    assert game._reveal_text is None
    engine.step(2)


def test_intro_navigation_waits_until_click_dispatch_finishes(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("PLAY")
    engine.step(2)
    game = arcade.game

    game.show_intro_page(1)
    engine.click("NEXT >")
    assert "STORYLINE" in engine.screen_text()
    engine.step(1)
    assert "CHARACTERS" in engine.screen_text()

    engine.click("SKIP INTRO")
    assert "CHARACTERS" in engine.screen_text()
    engine.step(1)

    assert "START GAME" in engine.screen_text()
    assert "CHARACTERS" not in engine.screen_text()
    assert not engine.application.quit_called


def test_exit_quits(engine, tmp_data):
    arcade = make_arcade(engine, tmp_data)
    engine.click("EXIT")
    engine.step(1)
    assert engine.application.quit_called


def test_menu_cards_are_all_playable_and_inside_the_screen(engine, tmp_data):
    from core.main_menu import CARD_STEP, CARD_W, card_positions
    pos = card_positions(9)
    assert len(pos) == 9 and len(set(pos)) == 9
    assert all(abs(x) + CARD_W / 2 <= 0.889 for x, _ in pos)            # fits a 16:9 screen
    assert CARD_STEP >= CARD_W
    arcade = make_arcade(engine, tmp_data)
    play_buttons = [t for t in engine.all_texts() if str(t.text) == "PLAY"]
    assert len(play_buttons) == 9


def test_new_games_launch_from_the_menu(engine, tmp_data):
    for gid, title in (("it_word_rain", "IT WORD RAIN"), ("code_runner", "CODE RUNNER")):
        arcade = make_arcade(engine, tmp_data)
        engine.step(2)
        arcade.menu.play(gid)
        engine.step(3)
        assert arcade.game is not None and arcade.game.game_id == gid
        assert "TITLE SCREEN" in engine.screen_text() and title in engine.screen_text()
        arcade.request_menu()
        engine.step(3)
        assert arcade.game is None and arcade.menu is not None

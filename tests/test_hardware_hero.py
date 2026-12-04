import pytest

from test_menu_flow import make_arcade


def test_component_data_is_complete_and_accurate(engine):
    from games.hardware_hero.components import MATCH_SETS, ORDER, PARTS, identify_prompts
    assert set(ORDER) == set(PARTS) and len(PARTS) == 8
    fn = {k: v["function"].lower() for k, v in PARTS.items()}
    assert "instructions" in fn["cpu"] and "temporar" in fn["ram"] and "graphics" in fn["gpu"]
    assert "connects" in fn["motherboard"] and "persistent" in fn["ssd"] and "power" in fn["psu"]
    assert len(identify_prompts()) == 8
    for lvl, pairs in MATCH_SETS.items():
        assert len({k for k, _ in pairs}) == len(pairs)


def test_assembly_rules(engine):
    from games.hardware_hero.assembly_system import Assembly
    a = Assembly(5)
    r = a.install("cpu_am5", "cpu")
    assert r["code"] == "needs_board" and a.mistakes == 1            # board first
    assert a.install("board", "motherboard")["ok"]
    assert a.install("cpu_lga", "cpu")["code"] == "incompatible"      # wrong socket
    assert a.install("ram_ddr4", "ram")["code"] == "incompatible"     # wrong memory type
    assert a.install("gpu", "cpu")["code"] == "wrong_slot"            # wrong place
    assert a.mistakes == 4 and not a.flawless
    for pid, slot in [("cpu_am5", "cpu"), ("ram_ddr5", "ram"), ("gpu", "gpu"), ("ssd", "ssd"),
                      ("psu", "psu"), ("fan", "fan")]:
        assert a.install(pid, slot)["ok"], pid
    assert a.complete and not a.flawless
    assert a.install("fan", "fan")["code"] == "already"               # repeat is rejected, not a mistake
    assert a.mistakes == 4


def test_flawless_level2(engine):
    from games.hardware_hero.assembly_system import Assembly
    a = Assembly(2)
    assert "motherboard" in a.filled                                  # pre-installed
    for pid, slot in [("cpu_am5", "cpu"), ("ram_ddr5", "ram"), ("gpu", "gpu"), ("ssd", "ssd")]:
        assert a.install(pid, slot)["points"] == 100
    assert a.flawless


def _open(engine, tmp_data, level, difficulty=1):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("hardware_hero")
    engine.step(2)
    g = arcade.game
    g.difficulty = difficulty
    g.start_level(level)
    g.begin_level()
    return arcade, g


def test_level1_identify_scoring_and_reveal(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 1)
    target = g.queue[0][0]
    wrong = next(k for k in g.parts3d if k != target)
    g.part_clicked(wrong)
    assert g.level_incorrect == 1 and g.level_score == 0 and len(g.queue) == 8
    g.part_clicked(target)
    assert g.level_score == 50 and len(g.queue) == 7
    # two wrong answers reveal the answer and move on without points
    t2 = g.queue[0][0]
    w2 = next(k for k in g.parts3d if k != t2)
    g.part_clicked(w2); g.part_clicked(w2)
    assert len(g.queue) == 6 and g.level_score == 50
    while g.queue:
        g.part_clicked(g.queue[0][0])
    engine.step(int(2 / 0.1), 0.1)
    assert g.state == "results" and arcade.profile.is_level_completed("hardware_hero", 1)


@pytest.mark.parametrize("level", [3, 4])
def test_match_levels(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level)
    keys = [k for k, _ in g.pairs]
    g._card_click(keys[0])                       # no selection yet: nothing happens
    assert g.level_score == 0
    g.part_clicked(keys[0]); g._card_click(keys[1])            # mismatch
    assert g.level_incorrect == 1 and g.level_score == 0
    for k in keys:
        g.part_clicked(k); g._card_click(k)
    assert g.level_score == 50 * len(keys)
    engine.step(int(2 / 0.1), 0.1)
    assert g.state == "results"


@pytest.mark.parametrize("level,diff", [(2, 0), (5, 1), (5, 2)])
def test_assembly_playthrough_flawless_bonus(engine, tmp_data, level, diff):
    arcade, g = _open(engine, tmp_data, level, diff)
    order = [("board", "motherboard"), ("cpu_am5", "cpu"), ("ram_ddr5", "ram"), ("gpu", "gpu"),
             ("ssd", "ssd"), ("psu", "psu"), ("fan", "fan")]
    for pid, slot in order:
        if pid in g.asm.parts:
            g.part_clicked(pid)
            g.slot_clicked(slot)
    assert g.asm.complete and g.asm.flawless
    engine.step(int(2 / 0.1), 0.1)
    assert g.state == "results"
    n = len(g.asm.required)          # pre-installed parts are not in `required`
    assert arcade.scores.level_best("hardware_hero", level) == 100 * n + 150


def test_mistakes_cost_points_and_hint(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 5)
    g.level_score = 100
    g.part_clicked("cpu_am5"); g.slot_clicked("cpu")             # board not installed yet
    assert g.level_score == 80 and g.asm.mistakes == 1
    g.hint()
    assert g.level_score == 70 and g.level_hints == 1
    g.part_clicked("board"); g.slot_clicked("motherboard")
    g.part_clicked("cpu_lga"); g.slot_clicked("cpu")             # incompatible
    assert g.level_score == 170 - 20 and g.asm.mistakes == 2

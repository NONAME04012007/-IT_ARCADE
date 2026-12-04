import pytest

from test_menu_flow import make_arcade


def test_dijkstra_and_congestion(engine):
    from games.packet_delivery.network import build_network
    from games.packet_delivery.routing import shortest_path
    net = build_network(2)
    cost, path = shortest_path(net, "C1", "S1")
    assert path[0] == "C1" and path[-1] == "S1"
    # R1-R3 is congested (cost 4 effective) so R1 route costs 1+2+4+1+1=9; R2 route 1+2+4+1+1=9; check against brute force
    cost_free, _ = shortest_path(net, "C1", "S1", use_congestion=False)
    assert cost >= cost_free


def test_every_level_tasks_reachable(engine):
    from games.packet_delivery.network import build_network
    from games.packet_delivery.packets import LEVEL_TASKS
    from games.packet_delivery.routing import shortest_path
    for lv, tasks in LEVEL_TASKS.items():
        net = build_network(lv)
        for t in tasks:
            if t[0] == "deliver":
                assert shortest_path(net, t[1], t[2])[0] is not None
            if t[0] == "identify":
                assert any(n.kind == t[1] for n in net.nodes.values())


def test_switch_puzzle_answers(engine):
    import random
    from games.packet_delivery.packets import make_switch_puzzle
    seen = set()
    for s in range(60):
        p = make_switch_puzzle(random.Random(s))
        assert len(set(p["table"].values())) == 4
        if p["answer"] == "flood":
            assert p["dst"] not in p["table"].values()
        else:
            assert p["table"][p["answer"]] == p["dst"]
        seen.add(p["answer"] == "flood")
    assert seen == {True, False}


def _bot(m, limit=4000):
    """Drive the mission along Dijkstra paths until done (headless)."""
    from games.packet_delivery.routing import shortest_path
    steps = 0
    while not m.done and steps < limit:
        steps += 1
        t = m.task
        if t[0] == "identify":
            m.answer_identify(t[1])
        elif t[0] == "switch":
            m.answer_switch(m.switch["answer"])
        elif not m.router.moving:
            goal = t[2] if m.carrying else t[1]
            _, path = shortest_path(m.net, m.router.node, goal)
            nxt = path[1]
            a, b = m.net.nodes[m.router.node].pos, m.net.nodes[nxt].pos
            ev = m.move_to(nxt)
            if ev and ev["type"] == "blocked":
                m.update(0.5)
        m.update(0.05)
    return steps


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_bot_completes_every_level(engine, level):
    from games.packet_delivery.packets import Mission
    m = Mission(level, 0)
    _bot(m)
    assert m.done and not m.failed and m.lost == 0


def test_blocked_link_and_lost_packet(engine):
    from games.packet_delivery.packets import Mission
    m = Mission(2, 1)
    m.update(0.1)
    m.timer = 0.05
    m.update(0.1)
    assert m.lost == 1 and any(e["type"] == "lost" for e in m.events)


def _open(engine, tmp_data, level, diff=0):
    arcade = make_arcade(engine, tmp_data)
    arcade.request_game("packet_delivery")
    engine.step(2)
    g = arcade.game
    g.difficulty = diff
    g.start_level(level)
    g.begin_level()
    return arcade, g


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_full_game_playthrough(engine, tmp_data, level):
    arcade, g = _open(engine, tmp_data, level)
    from games.packet_delivery.routing import shortest_path
    for _ in range(6000):
        if g.state != "playing":
            break
        m = g.mission
        t = m.task
        if t[0] == "identify":
            g.node_clicked(next(n.id for n in m.net.nodes.values() if n.kind == t[1]))
        elif t[0] == "switch":
            g.switch_answer(m.switch["answer"])
        elif not m.router.moving:
            goal = t[2] if m.carrying else t[1]
            g.node_clicked(shortest_path(m.net, m.router.node, goal)[1][1])
        engine.step(1, 0.05)
    assert g.state == "results"
    assert arcade.profile.is_level_completed("packet_delivery", level)
    assert arcade.scores.level_best("packet_delivery", level) > 0


def test_too_many_lost_packets_fails(engine, tmp_data):
    arcade, g = _open(engine, tmp_data, 2)
    m = g.mission
    m.tasks = [("deliver", "C1", "S1")] * 4       # packets always start at the router
    m.i = -1
    m._advance()
    engine.step(4000, 0.1)                         # never move: three packets time out
    assert m.lost == 3 and g.state in ("gameover", "results")
    assert not arcade.profile.is_level_completed("packet_delivery", 2)


def test_completion_stops_tick_before_destroyed_task_hud_updates(engine, tmp_data, monkeypatch):
    arcade, game = _open(engine, tmp_data, 1)
    game.mission.tasks = [("deliver", "C1", "S1")]
    game.mission.i = 0
    game.mission.carrying = True

    class StaleTaskLabel:
        @property
        def text(self):
            return ""

        @text.setter
        def text(self, value):
            raise AssertionError("task HUD updated after the results screen was built")

    game.task_lab = StaleTaskLabel()
    monkeypatch.setattr(game, "_after", game.complete_level)

    game.tick(0)

    assert game.state == "results"

"""Packet Delivery mission logic: tasks, delivery tracking, switch tables, device identification."""
import random

from games.packet_delivery.network import KINDS, build_network
from games.packet_delivery.routing import Failures, Router, path_world_length, shortest_path

DELIVER_POINTS, SHORTEST_BONUS, WRONG_ROUTE, LOST_PACKET, ID_POINTS = 100, 50, 20, 30, 50
MAX_LOST = 3
TIME_FACTOR = (1.3, 1.0, 0.8)

DEVICE_INFO = {
    "client": "A client is a computer or phone that requests services and data from servers.",
    "server": "A server provides services and data to clients, such as web pages or files.",
    "router": "A router connects different networks and forwards packets using IP addresses.",
    "switch": "A switch connects devices inside one network and forwards frames using MAC addresses.",
    "ap": "An access point lets wireless devices join the wired network.",
}

# level -> ordered tasks.  ("identify", kind) / ("switch",) / ("deliver", src, dst)
LEVEL_TASKS = {
    1: [("identify", "switch"), ("identify", "server"), ("identify", "ap"),
        ("deliver", "PC1", "SRV"), ("deliver", "PC2", "AP"), ("deliver", "AP", "PC1")],
    2: [("deliver", "C1", "S1"), ("deliver", "S1", "C1"), ("deliver", "C1", "S1")],
    3: [("switch",), ("switch",), ("switch",), ("deliver", "H1", "H5"), ("deliver", "H4", "H2")],
    4: [("identify", "router"), ("deliver", "HQ", "DC"), ("deliver", "DC", "HQ"), ("identify", "server"),
        ("deliver", "HQ", "DC")],
    5: [("deliver", "PCa", "SRVb"), ("deliver", "SRVb", "PCa"), ("switch",), ("deliver", "PCa", "SRVb"),
        ("deliver", "SRVb", "PCa")],
}


def make_switch_puzzle(rng):
    """A MAC address table and an incoming frame. Unknown MAC -> flood."""
    macs = [f"AA:BB:CC:00:00:{rng.randint(1, 99):02X}" for _ in range(8)]
    macs = list(dict.fromkeys(macs))[:4]
    while len(macs) < 4:
        macs.append(f"AA:BB:CC:00:01:{len(macs):02X}")
    table = {port: mac for port, mac in zip((1, 2, 3, 4), macs)}
    if rng.random() < 0.25:
        dst, answer = "AA:BB:CC:00:09:FF", "flood"
    else:
        answer = rng.choice([1, 2, 3, 4])
        dst = table[answer]
    why = ("The switch looks the destination MAC up in its table and sends the frame only out of port "
           f"{answer}." if answer != "flood" else
           "The MAC is not in the table, so the switch floods the frame out of every port except the one it "
           "arrived on, and learns the address from the reply.")
    return dict(table=table, dst=dst, answer=answer, explain=why)


class Mission:
    """All rules in one headless object; the game only renders its state and events."""

    def __init__(self, level, difficulty=1, seed=None):
        self.level, self.difficulty = level, difficulty
        rng = random.Random(seed if seed is not None else level * 53 + difficulty)
        self.rng = rng
        self.net = build_network(level)
        self.fail = Failures(self.net, difficulty)
        self.tasks = list(LEVEL_TASKS[level])
        first = next(t for t in self.tasks if t[0] == "deliver")
        self.router = Router(self.net, first[1])
        self.i = 0
        self.t = 0.0
        self.carrying = False
        self.cost = 0
        self.route_mistakes = 0
        self.timer = 0.0
        self.lost = 0
        self.delivered = 0
        self.switch = None
        self.id_wrong = 0
        self.done = False
        self.failed = False
        self.events = []
        self._enter_task()

    # ---- task flow -----------------------------------------------------
    @property
    def task(self):
        return None if self.done else self.tasks[self.i]

    def _enter_task(self):
        t = self.task
        self.carrying = False
        self.cost = 0
        self.route_mistakes = 0
        self.id_wrong = 0
        self.switch = make_switch_puzzle(self.rng) if t and t[0] == "switch" else None
        if t and t[0] == "deliver":
            self.optimal, self.opt_path = shortest_path(self.net, t[1], t[2])
            length = path_world_length(self.net, self.opt_path)
            self.time_limit = (length / Router.SPEED * 2.4 + 10) * TIME_FACTOR[self.difficulty]
            if not self.router.moving and self.router.node == t[1]:
                self._pickup()

    def _pickup(self):
        self.carrying = True
        self.cost = 0
        self.timer = self.time_limit
        self.events.append(dict(type="pickup", src=self.task[1], dst=self.task[2]))

    def _advance(self):
        self.i += 1
        if self.i >= len(self.tasks):
            self.done = True
            self.events.append(dict(type="level_done"))
        else:
            self._enter_task()

    # ---- player actions --------------------------------------------------
    def press(self, dx, dz):
        """Steer the router toward (dx, dz). Returns the event dict (also queued)."""
        t = self.task
        if self.done or not t or t[0] != "deliver":
            return None
        r = self.router
        if r.moving:
            ex = self.net.nodes[r.target].pos[0] - self.net.nodes[r.node].pos[0]
            ez = self.net.nodes[r.target].pos[1] - self.net.nodes[r.node].pos[1]
            if ex * dx + ez * dz < 0:
                r.reverse()
            return None
        edge = r.choose_edge(dx, dz)
        if edge is None:
            return self._ev(dict(type="nolink"))
        if self.fail.state(edge, self.t) == "down":
            if self.carrying:
                self.route_mistakes += 1
            return self._ev(dict(type="blocked", edge=edge, carrying=self.carrying))
        r.start(edge)
        return self._ev(dict(type="depart", edge=edge))

    def move_to(self, node_id):
        """Click-to-route: head for an adjacent node."""
        r = self.router
        if r.moving or self.done:
            return None
        e = self.net.edge_between(r.node, node_id)
        if e is None:
            return self._ev(dict(type="nolink"))
        a, b = self.net.nodes[r.node].pos, self.net.nodes[node_id].pos
        return self.press(b[0] - a[0], b[1] - a[1])

    def answer_switch(self, choice):
        """choice: port number 1-4 or 'flood'. Returns (correct, explanation)."""
        if not self.switch:
            return None
        ok = choice == self.switch["answer"]
        expl = self.switch["explain"]
        if ok:
            self._ev(dict(type="switch_ok"))
            self._advance()
        else:
            self.id_wrong += 1
            self._ev(dict(type="switch_wrong"))
            if self.id_wrong >= 2:
                self._advance()
        return ok, expl

    def answer_identify(self, node_kind):
        """The player clicked a device of this kind. Returns (correct, explanation, revealed)."""
        t = self.task
        if self.done or not t or t[0] != "identify":
            return None
        want = t[1]
        ok = node_kind == want
        if ok:
            self._ev(dict(type="id_ok"))
            self._advance()
            return True, DEVICE_INFO[want], False
        self.id_wrong += 1
        self._ev(dict(type="id_wrong"))
        reveal = self.id_wrong >= 2
        if reveal:
            self._advance()
        return False, DEVICE_INFO[node_kind] + (" The target was the " + KINDS[want] + "." if reveal else ""), reveal

    # ---- simulation -------------------------------------------------------
    def _ev(self, e):
        self.events.append(e)
        return e

    def update(self, dt):
        if self.done:
            return
        self.t += dt
        t = self.task
        if t and t[0] == "deliver" and self.carrying:
            self.timer -= dt
            if self.timer <= 0:
                self.lost += 1
                self._ev(dict(type="lost", src=t[1], dst=t[2]))
                if self.lost >= MAX_LOST:
                    self.failed = True
                self._advance()
                return
        arrival = self.router.update(dt)
        if arrival is None:
            return
        edge, node = arrival
        t = self.task
        if not t or t[0] != "deliver":
            return
        if self.carrying:
            self.cost += edge.effective
            self._ev(dict(type="hop", node=node, cost=self.cost))
            if node == t[2]:
                shortest = self.cost == self.optimal
                self.delivered += 1
                self._ev(dict(type="delivered", shortest=shortest, cost=self.cost, optimal=self.optimal,
                              mistakes=self.route_mistakes, path=self.opt_path))
                self._advance()
        elif node == t[1]:
            self._pickup()

    def take_events(self):
        ev, self.events = self.events, []
        return ev

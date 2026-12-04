"""GAME 06 - PACKET DELIVERY: steer ROUTER-01 through a 3D network, delivering packets."""
from ursina import Entity, Vec3, camera

from core.game_base import BaseGame
from core.ui_manager import button, clear, label, panel, wrap
from games.packet_delivery import story
from games.packet_delivery.environment import NetworkWorld, camera_for
from games.packet_delivery.network import KINDS
from games.packet_delivery.packets import (DELIVER_POINTS, ID_POINTS, LOST_PACKET, SHORTEST_BONUS, WRONG_ROUTE,
                                           Mission)

DIRS = {"w": (0, 1), "up arrow": (0, 1), "s": (0, -1), "down arrow": (0, -1),
        "a": (-1, 0), "left arrow": (-1, 0), "d": (1, 0), "right arrow": (1, 0)}
WHO = "NETWORK GUIDE NOVA"
MM = dict(cx=0.62, cy=-0.02, w=0.55, h=0.30)      # minimap box (screen units)


class PacketDeliveryGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.mission = None
        self.world = None
        self.mm = None
        self.sw = None

    def build_backdrop(self):
        from games.packet_delivery.network import build_network
        net = build_network(2)
        self.world = NetworkWorld(self.root, net, lambda n: None)
        camera.position = camera_for(net)
        camera.rotation = Vec3(55, 0, 0)

    def build_level(self, level):
        self.mission = Mission(level, self.difficulty)
        net = self.mission.net
        self.world = NetworkWorld(self.root, net, self.node_clicked)
        camera.position = camera_for(net)
        camera.rotation = Vec3(55, 0, 0)
        self.mm = Entity(parent=self.screen)
        self.sw = Entity(parent=self.screen)
        self.task_lab = label(self.screen, "", 0.0, 0.36, 0.95, "gold")
        self._minimap()
        self.say(self.level_info["brief"], "info", WHO, 8.0)
        self._task_ui()

    def teardown_level(self):
        self.mission = None

    # ---------------------------------------------------------------- UI
    def _minimap(self):
        m = self.mission
        panel(self.mm, MM["cx"], MM["cy"], MM["w"] + 0.1, MM["h"] + 0.1, fill="bg2", border="cyan", alpha=0.8)
        xs = [n.pos[0] for n in m.net.nodes.values()]
        zs = [n.pos[1] for n in m.net.nodes.values()]
        self._mm_range = (min(xs), max(xs), min(zs), max(zs))
        for n in m.net.nodes.values():
            x, y = self._mm_xy(n.pos)
            button(self.mm, n.id, x, y, 0.045, 0.04, on_click=lambda nid=n.id: self.node_clicked(nid),
                   text_scale=0.5, border_color="gold" if n.kind == "switch" else "cyan")

    def _mm_xy(self, pos):
        x0, x1, z0, z1 = self._mm_range
        fx = (pos[0] - x0) / max(1, x1 - x0) - 0.5
        fz = (pos[1] - z0) / max(1, z1 - z0) - 0.5
        return MM["cx"] + fx * MM["w"], MM["cy"] + fz * MM["h"]

    def _task_ui(self):
        m = self.mission
        clear(self.sw)
        t = m.task
        if t is None:
            return
        if t[0] == "deliver":
            self.task_lab.text = f"DELIVER: {t[1]} -> {t[2]}   (packet {m.delivered + 1})"
            self.set_status(f"Lost {m.lost}/3 | task {m.i + 1}/{len(m.tasks)}", "muted")
        elif t[0] == "identify":
            self.task_lab.text = f"IDENTIFY: click the {KINDS[t[1]].upper()}"
            self.set_status(f"Task {m.i + 1}/{len(m.tasks)}", "muted")
        else:
            self.task_lab.text = "SWITCH: where does this frame go?"
            self.set_status(f"Task {m.i + 1}/{len(m.tasks)}", "muted")
            self._switch_ui()

    def _switch_ui(self):
        s = self.mission.switch
        panel(self.sw, -0.45, 0.0, 0.8, 0.5, fill="bg2", border="gold", alpha=0.9)
        label(self.sw, "MAC ADDRESS TABLE", -0.45, 0.2, 0.9, "gold")
        rows = "\n".join(f"Port {p}: {mac}" for p, mac in s["table"].items())
        label(self.sw, rows, -0.8, 0.14, 0.8, "text", origin=(-0.5, 0.5))
        label(self.sw, f"Incoming frame for\n{s['dst']}", -0.45, -0.07, 0.8, "cyan")
        for k in range(4):
            button(self.sw, f"PORT {k + 1}", -0.76 + k * 0.145, -0.16, 0.13, 0.05,
                   on_click=lambda p=k + 1: self.switch_answer(p), text_scale=0.7)
        button(self.sw, "FLOOD", -0.45, -0.22, 0.2, 0.05, on_click=lambda: self.switch_answer("flood"),
               text_scale=0.8, border_color="purple")

    # ---------------------------------------------------------- actions
    def switch_answer(self, choice):
        r = self.mission.answer_switch(choice) if self.mission else None
        if r is None:
            return
        ok, expl = r
        if ok:
            self.award(ID_POINTS, True, "Correct! " + expl, WHO)
        else:
            self.penalize(0, "Not quite. " + expl, WHO)
        self._after()

    def node_clicked(self, nid):
        m = self.mission
        if m is None or self.state != "playing" or self.paused or m.done:
            return
        t = m.task
        if t[0] == "identify":
            r = m.answer_identify(m.net.nodes[nid].kind)
            if r:
                ok, expl, _ = r
                if ok:
                    self.award(ID_POINTS, True, "Correct! " + expl, WHO)
                else:
                    self.penalize(0, "Not that one. " + expl, WHO)
        elif t[0] == "deliver":
            m.move_to(nid)
        self._after()

    def handle_key(self, key):
        m = self.mission
        if m and key in DIRS and m.task and m.task[0] == "deliver":
            m.press(*DIRS[key])
            self._after()

    def _after(self):
        """Turn mission events into scoring/feedback."""
        m = self.mission
        if m is None:
            return
        for ev in m.take_events():
            k = ev["type"]
            if k == "blocked":
                if ev["carrying"]:
                    self.penalize(WRONG_ROUTE, "That link is down! Choose another route.", WHO)
                else:
                    self.say("That link is down right now.", "warn", WHO, 3)
            elif k == "nolink":
                self.say("No link in that direction.", "warn", WHO, 2)
            elif k == "pickup":
                self.say(f"Packet picked up. Deliver it to {ev['dst']}.", "info", WHO, 4)
            elif k == "delivered":
                self.award(DELIVER_POINTS, True, f"Delivered! Route cost {ev['cost']} (best {ev['optimal']}).", WHO)
                if ev["shortest"]:
                    self.bonus(SHORTEST_BONUS, "Lowest-cost route!")
                self.fx.burst(Vec3(*(m.router.pos[0], 2, m.router.pos[1])), "#34d399", 14, 3.0)
            elif k == "lost":
                self.penalize(LOST_PACKET, f"Packet lost: it took too long. ({m.lost}/3)", WHO)
                if m.failed:
                    self.fail_level("Too many packets were lost.", lesson=self.level_info["edu"])
                    return
            elif k == "level_done":
                self.complete_level(lesson=self.level_info["edu"])
                return
        if self.mission and not self.mission.done:
            self._task_ui()

    def tick(self, dt):
        m = self.mission
        if m is None:
            return
        m.update(dt)
        self.world.update(dt, m)
        self._after()
        if self.state != "playing":
            return
        t = m.task
        if m and t and t[0] == "deliver" and m.carrying:
            self.task_lab.text = f"DELIVER: {t[1]} -> {t[2]}   time {max(0, m.timer):4.1f}s   cost {m.cost}"

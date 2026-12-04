"""3D network world: devices, links, the router and its packet."""
import math

from ursina import Entity, Vec3

from core.fx import ball, box
from games.packet_delivery.network import UNIT

KIND_COLOR = {"client": "#60a5fa", "server": "#a855f7", "router": "#2dd4bf", "switch": "#fbbf24", "ap": "#f472b6"}
STATE_COLOR = {"up": "#22d3ee", "warn": "#ff4d5e", "down": "#475569"}


def bounds(net):
    xs = [n.pos[0] for n in net.nodes.values()]
    zs = [n.pos[1] for n in net.nodes.values()]
    return min(xs), max(xs), min(zs), max(zs)


def camera_for(net):
    x0, x1, z0, z1 = bounds(net)
    w = max(x1 - x0, (z1 - z0) * 1.6, 12)
    return Vec3((x0 + x1) / 2, w * 0.85 + 8, (z0 + z1) / 2 - w * 0.55 - 4)


class NetworkWorld:
    def __init__(self, root, net, on_node_click):
        self.net = net
        self.root = Entity(parent=root)
        r = self.root
        x0, x1, z0, z1 = bounds(net)
        box(r, ((x0 + x1) / 2, -0.4, (z0 + z1) / 2), (x1 - x0 + 20, 0.2, z1 - z0 + 20), "#03101a")
        self.edges = {}
        for e in net.edges:
            a, b = net.nodes[e.a].pos, net.nodes[e.b].pos
            ent = box(r, ((a[0] + b[0]) / 2, 0.05, (a[1] + b[1]) / 2), (0.35, 0.12, net.length(e)), STATE_COLOR["up"], 0.8)
            ent.rotation_y = math.degrees(math.atan2(b[0] - a[0], b[1] - a[1]))
            self.edges[e.index] = ent
        self.nodes = {}
        for n in net.nodes.values():
            m = Entity(parent=r, position=Vec3(n.pos[0], 0, n.pos[1]))
            c = KIND_COLOR[n.kind]
            box(m, (0, 0.5, 0), (2.4, 1.0, 2.4) if n.kind != "switch" else (3.2, 0.8, 2.0), c, 0.9)
            if n.kind == "server":
                box(m, (0, 1.6, 0), (1.8, 1.2, 1.8), c, 0.9)
            elif n.kind == "ap":
                ball(m, (0, 2.0, 0), 1.0, c, 0.9)
            elif n.kind == "client":
                box(m, (0, 1.4, 0.6), (2.0, 1.2, 0.2), "#0b1430", 1.0)
            hit = Entity(parent=m, model="cube", position=Vec3(0, 1, 0), scale=(3.4, 2.4, 3.4), collider="box",
                         visible=False)
            hit.on_click = lambda nid=n.id: on_node_click(nid)
            self.nodes[n.id] = m
        self.router = Entity(parent=r, position=Vec3(0, 1.6, 0))
        ball(self.router, (0, 0, 0), 1.2, "#ffffff", 0.95)
        self.packet = box(self.router, (0, 1.3, 0), 0.8, "#fbbf24", 0.95)
        self.packet.enabled = False
        self.t = 0.0

    def update(self, dt, mission):
        self.t += dt
        for e in self.net.edges:
            s = mission.fail.state(e, mission.t)
            colr = "#fb923c" if (e.congested and s == "up") else STATE_COLOR[s]
            if s == "warn" and int(self.t * 6) % 2:
                colr = "#475569"
            ent = self.edges[e.index]
            from core.ui_manager import col
            ent.color = col(colr, 0.85)
        x, z = mission.router.pos
        self.router.position = Vec3(x, 1.6 + math.sin(self.t * 4) * 0.15, z)
        self.packet.enabled = mission.carrying
        self.packet.rotation_y += 120 * dt

"""Routing algorithms and router movement. Pure Python."""
import heapq
import math


def shortest_path(net, src, dst, use_congestion=True):
    """Dijkstra. Returns (cost, [node ids]) or (None, []) if unreachable."""
    dist = {src: 0}
    prev = {}
    heap = [(0, src)]
    while heap:
        d, n = heapq.heappop(heap)
        if n == dst:
            break
        if d > dist.get(n, math.inf):
            continue
        for e in net.adj[n]:
            m = e.other(n)
            nd = d + (e.effective if use_congestion else e.cost)
            if nd < dist.get(m, math.inf):
                dist[m] = nd
                prev[m] = n
                heapq.heappush(heap, (nd, m))
    if dst not in dist:
        return None, []
    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    return dist[dst], path[::-1]


def path_world_length(net, path):
    return sum(net.length(net.edge_between(a, b)) for a, b in zip(path, path[1:]))


class Failures:
    """Temporary link failures: up -> warning flicker -> down -> up (per flaky edge, staggered)."""
    PERIOD, WARN = 18.0, 2.0

    def __init__(self, net, difficulty=1):
        self.down_len = (3.5, 5.0, 6.5)[difficulty]
        self.offset = {e.index: (i * 7.0) % self.PERIOD for i, e in enumerate(e for e in net.edges if e.flaky)}

    def state(self, edge, t):
        if not edge.flaky:
            return "up"
        phase = (t + self.offset[edge.index]) % self.PERIOD
        if phase < self.PERIOD - self.down_len - self.WARN:
            return "up"
        return "warn" if phase < self.PERIOD - self.down_len else "down"


class Router:
    """ROUTER-01: sits on a node or travels along an edge."""
    SPEED = 6.0
    CONGESTED_FACTOR = 0.5

    def __init__(self, net, node):
        self.net = net
        self.node = node            # current node when idle, origin node when travelling
        self.edge = None
        self.target = None
        self.progress = 0.0         # 0..1 along the edge from self.node to self.target

    @property
    def moving(self):
        return self.edge is not None

    @property
    def pos(self):
        a = self.net.nodes[self.node].pos
        if not self.moving:
            return a
        b = self.net.nodes[self.target].pos
        return (a[0] + (b[0] - a[0]) * self.progress, a[1] + (b[1] - a[1]) * self.progress)

    def choose_edge(self, dx, dz):
        """The edge whose direction best matches (dx, dz), or None."""
        norm = math.hypot(dx, dz)
        if not norm:
            return None
        a = self.net.nodes[self.node].pos
        best, best_dot = None, 0.5
        for e in self.net.adj[self.node]:
            b = self.net.nodes[e.other(self.node)].pos
            vx, vz = b[0] - a[0], b[1] - a[1]
            d = (vx * dx + vz * dz) / (math.hypot(vx, vz) * norm)
            if d > best_dot:
                best, best_dot = e, d
        return best

    def start(self, edge):
        self.edge, self.target, self.progress = edge, edge.other(self.node), 0.0

    def reverse(self):
        """Turn back mid-edge."""
        if self.moving:
            self.node, self.target = self.target, self.node
            self.progress = 1.0 - self.progress

    def update(self, dt):
        """Advance. Returns (edge, arrived_node) when an edge has just been completed, else None."""
        if not self.moving:
            return None
        length = self.net.length(self.edge)
        speed = self.SPEED * (self.CONGESTED_FACTOR if self.edge.congested else 1.0)
        self.progress += speed * dt / length
        if self.progress >= 1.0:
            edge, arrived = self.edge, self.target
            self.node, self.edge, self.target, self.progress = arrived, None, None, 0.0
            return edge, arrived
        return None

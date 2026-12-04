"""Network graphs for the five levels. Pure Python. All addresses are private (RFC 1918)."""
import math

KINDS = {"client": "Client", "server": "Server", "router": "Router", "switch": "Switch", "ap": "Access Point"}
UNIT = 6.0     # world units per grid unit


class Node:
    def __init__(self, id, kind, gx, gz, ip=""):
        self.id, self.kind, self.ip = id, kind, ip
        self.pos = (gx * UNIT, gz * UNIT)


class Edge:
    def __init__(self, index, a, b, cost, congested=False, flaky=False):
        self.index, self.a, self.b, self.cost = index, a, b, cost
        self.congested, self.flaky = congested, flaky

    @property
    def effective(self):
        return self.cost * (2 if self.congested else 1)

    def other(self, n):
        return self.b if n == self.a else self.a


class Network:
    def __init__(self, nodes, edges):
        self.nodes = {n.id: n for n in nodes}
        self.edges = [Edge(i, *e[:3], **(e[3] if len(e) > 3 else {})) for i, e in enumerate(edges)]
        self.adj = {n: [] for n in self.nodes}
        for e in self.edges:
            self.adj[e.a].append(e)
            self.adj[e.b].append(e)

    def length(self, edge):
        return math.dist(self.nodes[edge.a].pos, self.nodes[edge.b].pos)

    def edge_between(self, a, b):
        return next((e for e in self.adj[a] if e.other(a) == b), None)


def N(id, kind, gx, gz, ip=""):
    return Node(id, kind, gx, gz, ip)


def _l1():
    return Network(
        [N("SW", "switch", 0, 0), N("PC1", "client", -2, -1, "192.168.1.10"), N("PC2", "client", -2, 1, "192.168.1.11"),
         N("SRV", "server", 2, 0, "192.168.1.50"), N("AP", "ap", 0, -2, "192.168.1.20")],
        [("PC1", "SW", 2), ("PC2", "SW", 2), ("SRV", "SW", 1), ("AP", "SW", 2), ("PC1", "PC2", 2)])


def _l2():
    return Network(
        [N("C1", "client", -4, 0, "10.0.1.10"), N("SW1", "switch", -2.5, 0), N("R1", "router", -1, -1.5, "10.0.0.1"),
         N("R2", "router", -1, 1.5, "10.0.0.2"), N("R3", "router", 1, 0, "10.0.0.3"), N("SW2", "switch", 2.5, 0),
         N("S1", "server", 4, 0, "10.0.2.50")],
        [("C1", "SW1", 1), ("SW1", "R1", 2), ("SW1", "R2", 2), ("R1", "R3", 2, dict(congested=True)),
         ("R2", "R3", 4), ("R1", "SW2", 5), ("R3", "SW2", 1), ("SW2", "S1", 1), ("R2", "SW2", 4)])


def _l3():
    return Network(
        [N("CORE", "switch", 0, 0), N("SA", "switch", -2.5, -1.5), N("SB", "switch", -2.5, 1.5), N("SC", "switch", 2.5, 0),
         N("H1", "client", -4.5, -2.5, "192.168.5.11"), N("H2", "client", -4.5, -0.5, "192.168.5.12"),
         N("H3", "client", -4.5, 0.5, "192.168.5.13"), N("H4", "client", -4.5, 2.5, "192.168.5.14"),
         N("H5", "client", 4.5, -1, "192.168.5.15"), N("H6", "server", 4.5, 1, "192.168.5.60")],
        [("SA", "CORE", 1), ("SB", "CORE", 1), ("SC", "CORE", 1), ("H1", "SA", 1), ("H2", "SA", 1), ("H3", "SB", 1),
         ("H4", "SB", 1), ("H5", "SC", 1), ("H6", "SC", 1), ("SA", "SB", 3)])


def _l4():
    return Network(
        [N("HQ", "client", -6, 0, "172.16.1.10"), N("RA", "router", -4, -2), N("RB", "router", -4, 2),
         N("ISP1", "router", -1, -3), N("ISP2", "router", -1, 0), N("ISP3", "router", -1, 3),
         N("RC", "router", 2, -2), N("RD", "router", 2, 2), N("DC", "server", 5, 0, "172.16.9.50")],
        [("HQ", "RA", 1), ("HQ", "RB", 1), ("RA", "ISP1", 2), ("RA", "ISP2", 3, dict(flaky=True)),
         ("RB", "ISP2", 2), ("RB", "ISP3", 2), ("ISP1", "RC", 3), ("ISP2", "RC", 2, dict(flaky=True)),
         ("ISP2", "RD", 2, dict(congested=True)), ("ISP3", "RD", 3), ("RC", "DC", 2), ("RD", "DC", 2),
         ("ISP1", "ISP2", 1)])


def _l5():
    return Network(
        [N("PCa", "client", -7, 0, "10.1.0.10"), N("SWa", "switch", -5.5, 0), N("Ra", "router", -4, 0, "10.1.0.1"),
         N("B1", "router", -1.5, -2.5), N("B2", "router", -1.5, 2.5), N("B3", "router", 1.5, -2.5),
         N("B4", "router", 1.5, 2.5), N("Rb", "router", 4, 0, "10.2.0.1"), N("SWb", "switch", 5.5, 0),
         N("SRVb", "server", 7, 0, "10.2.0.50")],
        [("PCa", "SWa", 1), ("SWa", "Ra", 1), ("Ra", "B1", 2), ("Ra", "B2", 2), ("B1", "B2", 2), ("B1", "B3", 2, dict(flaky=True)),
         ("B2", "B4", 2, dict(flaky=True)), ("B3", "B4", 2), ("B3", "Rb", 2), ("B4", "Rb", 2, dict(congested=True)),
         ("Rb", "SWb", 1), ("SWb", "SRVb", 1), ("B1", "B4", 5)])


BUILDERS = {1: _l1, 2: _l2, 3: _l3, 4: _l4, 5: _l5}


def build_network(level):
    return BUILDERS[level]()

"""Procedural multi-part 3D emblems, one per game.

Used as the rotating "3D thumbnail" on menu cards and on each game's title screen.
Everything is built from cubes and spheres (no external assets).
"""
import math

from ursina import Entity, Vec3

from core.ui_manager import col


def _p(parent, model, pos, scale, color_name, rot=(0, 0, 0), alpha=1.0):
    return Entity(parent=parent, model=model, position=Vec3(*pos), scale=Vec3(*scale) if
                  isinstance(scale, (tuple, list)) else scale, rotation=Vec3(*rot),
                  color=col(color_name, alpha))


def _bug(r):
    _p(r, "sphere", (0, 0, 0), (0.7, 0.5, 0.9), "#a855f7")
    _p(r, "sphere", (0, 0.05, 0.5), (0.4, 0.35, 0.35), "#3b82f6")
    for sx in (-1, 1):
        _p(r, "sphere", (sx * 0.1, 0.12, 0.66), 0.1, "cyan")
        for i, z in enumerate((-0.25, 0.0, 0.25)):
            _p(r, "cube", (sx * 0.45, -0.18, z), (0.35, 0.05, 0.05), "#9fb3d9", rot=(0, 0, sx * 25))
        _p(r, "cube", (sx * 0.2, 0.28, 0.75), (0.04, 0.3, 0.04), "#22d3ee", rot=(0, 0, sx * -20))


def _envelope(r):
    _p(r, "cube", (0, -0.1, 0), (1.0, 0.65, 0.08), "#e2e8f0")
    _p(r, "cube", (-0.25, 0.05, -0.05), (0.62, 0.05, 0.05), "#ef4444", rot=(0, 0, -35))
    _p(r, "cube", (0.25, 0.05, -0.05), (0.62, 0.05, 0.05), "#ef4444", rot=(0, 0, 35))
    for i in range(10):
        a = i / 10 * math.tau
        _p(r, "cube", (0.35 + math.cos(a) * 0.22, 0.25 + math.sin(a) * 0.22, -0.12), 0.07, "cyan")
    _p(r, "cube", (0.55, 0.0, -0.12), (0.05, 0.32, 0.05), "cyan", rot=(0, 0, 40))


def _chip(r):
    _p(r, "cube", (0, 0, 0), (0.8, 0.8, 0.12), "#16a34a")
    _p(r, "cube", (0, 0, -0.1), (0.45, 0.45, 0.08), "#1e293b")
    _p(r, "cube", (0, 0, -0.16), (0.2, 0.2, 0.05), "cyan")
    for i in range(5):
        o = -0.32 + i * 0.16
        for s in (-1, 1):
            _p(r, "cube", (o, s * 0.5, 0), (0.06, 0.18, 0.05), "gold")
            _p(r, "cube", (s * 0.5, o, 0), (0.18, 0.06, 0.05), "gold")


def _shield(r):
    _p(r, "cube", (0, 0.1, 0), (0.8, 0.8, 0.12), "#3b82f6")
    _p(r, "cube", (0, -0.28, 0), (0.55, 0.55, 0.12), "#3b82f6", rot=(0, 0, 45))
    _p(r, "cube", (0, 0.1, -0.08), (0.55, 0.55, 0.06), "#0a1236")
    _p(r, "cube", (0, -0.2, -0.08), (0.38, 0.38, 0.06), "#0a1236", rot=(0, 0, 45))
    _p(r, "cube", (0, 0.05, -0.14), (0.1, 0.5, 0.04), "cyan")
    _p(r, "cube", (0, 0.1, -0.14), (0.4, 0.1, 0.04), "cyan")


def _lock(r):
    _p(r, "cube", (0, -0.15, 0), (0.75, 0.6, 0.35), "#fbbf24")
    _p(r, "cube", (-0.25, 0.28, 0), (0.1, 0.5, 0.1), "#cbd5e1")
    _p(r, "cube", (0.25, 0.28, 0), (0.1, 0.5, 0.1), "#cbd5e1")
    _p(r, "cube", (0, 0.5, 0), (0.6, 0.1, 0.1), "#cbd5e1")
    _p(r, "sphere", (0, -0.1, -0.19), 0.12, "#0a1236")
    _p(r, "cube", (0, -0.25, -0.19), (0.05, 0.2, 0.03), "#0a1236")


def _router(r):
    _p(r, "cube", (0, -0.15, 0), (1.0, 0.25, 0.6), "#1e3a8a")
    for i, x in enumerate((-0.35, 0, 0.35)):
        _p(r, "cube", (x, 0.2, 0), (0.05, 0.5, 0.05), "#9fb3d9", rot=(0, 0, (i - 1) * 12))
        _p(r, "sphere", (x + (i - 1) * 0.05, 0.47, 0), 0.08, "cyan")
        _p(r, "sphere", (x, -0.12, -0.31), 0.07, "#34d399")
    _p(r, "cube", (0.7, 0.35, 0), 0.18, "#a855f7", rot=(20, 30, 0))


def _braces(r):
    for s in (-1, 1):
        x = s * 0.4
        _p(r, "cube", (x, 0, 0), (0.08, 0.7, 0.1), "cyan")
        _p(r, "cube", (x - s * 0.12, 0.35, 0), (0.25, 0.08, 0.1), "cyan")
        _p(r, "cube", (x - s * 0.12, -0.35, 0), (0.25, 0.08, 0.1), "cyan")
        _p(r, "cube", (x + s * 0.1, 0, 0), (0.18, 0.08, 0.1), "cyan")
    _p(r, "cube", (0, -0.15, 0), (0.12, 0.45, 0.1), "#a855f7", rot=(0, 0, 18))
    _p(r, "cube", (0, -0.35, 0), (0.3, 0.07, 0.1), "#a855f7")


def _rain(r):
    """A keycap with word-blocks raining onto it."""
    _p(r, "cube", (0, -0.4, 0), (0.9, 0.22, 0.6), "#1e3a8a")
    _p(r, "cube", (0, -0.25, -0.05), (0.7, 0.1, 0.45), "cyan")
    for i, (x, y, w) in enumerate(((-0.35, 0.5, 0.4), (0.25, 0.25, 0.5), (-0.1, -0.02, 0.35))):
        _p(r, "cube", (x, y, 0), (w, 0.14, 0.1), "#a855f7" if i % 2 else "#fbbf24")
        _p(r, "cube", (x, y + 0.2, 0), (0.03, 0.18, 0.03), "#9fb3d9", alpha=0.7)


def _runner(r):
    """A pixel runner with a backpack and a finish flag."""
    _p(r, "cube", (0, -0.45, 0), (1.1, 0.12, 0.3), "#34d399")
    _p(r, "cube", (-0.25, -0.05, 0), (0.32, 0.45, 0.2), "#22d3ee")
    _p(r, "cube", (-0.25, 0.28, 0), (0.28, 0.26, 0.2), "#f2c9a0")
    _p(r, "cube", (-0.25, 0.4, 0), (0.3, 0.1, 0.22), "#1e293b")
    _p(r, "cube", (-0.46, -0.03, 0.1), (0.14, 0.34, 0.14), "#a855f7")
    _p(r, "cube", (0.45, 0.0, 0), (0.05, 0.9, 0.05), "#cbd5e1")
    _p(r, "cube", (0.58, 0.32, 0), (0.25, 0.18, 0.04), "#fbbf24")


_BUILDERS = {
    "bug_hunter": _bug, "phishing_detective": _envelope, "hardware_hero": _chip,
    "digital_shield": _shield, "password_master": _lock, "packet_delivery": _router,
    "java_debugger": _braces, "it_word_rain": _rain, "code_runner": _runner,
}


def build_emblem(game_id, parent, scale=0.1, position=(0, 0, 0)):
    """Create the emblem as a child of `parent`. Returns the root Entity to spin."""
    root = Entity(parent=parent, position=Vec3(*position), scale=scale)
    _BUILDERS.get(game_id, _chip)(root)
    return root

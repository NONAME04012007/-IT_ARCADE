"""Lightweight particle effects and 3D helpers shared by every game.

Particles are plain cube entities with a velocity and a lifetime, updated by the
owning game's update loop. The budget scales with the graphics-quality setting.
"""
import math
import random

from ursina import Entity, Vec3, destroy

from core.ui_manager import col

MAX_PARTICLES = 160
_shader = None


def configure_shading(quality_index):
    """Choose a lit shader by graphics quality (0 Low = flat/unlit). Never raises."""
    global _shader
    _shader = None
    try:
        if quality_index >= 2:
            from ursina.shaders import lit_with_shadows_shader
            _shader = lit_with_shadows_shader
        elif quality_index == 1:
            from ursina.shaders import basic_lighting_shader
            _shader = basic_lighting_shader
    except Exception as exc:
        print(f"[fx] lit shader unavailable, using flat shading: {exc}")
        _shader = None


def current_shader():
    return _shader


class FxSystem:
    def __init__(self, parent, settings):
        self.parent = parent
        self.settings = settings
        self.items = []  # [entity, velocity Vec3, life, max_life, gravity]

    def burst(self, position, color_name="cyan", count=14, speed=2.5, size=0.12,
              life=0.7, gravity=2.0):
        n = max(1, int(count * self.settings.particle_scale))
        for _ in range(n):
            if len(self.items) >= MAX_PARTICLES:
                break
            e = Entity(parent=self.parent, model="cube", position=position,
                       scale=size, color=col(color_name, 0.95))
            ang = random.uniform(0, math.tau)
            up = random.uniform(0.2, 1.0)
            v = Vec3(math.cos(ang), up, math.sin(ang)) * random.uniform(0.3, 1.0) * speed
            self.items.append([e, v, life, life, gravity])

    def update(self, dt):
        alive = []
        for item in self.items:
            e, v, life, max_life, g = item
            life -= dt
            if life <= 0:
                destroy(e)
                continue
            v = Vec3(v[0], v[1] - g * dt, v[2])
            e.position += v * dt
            e.scale = e.scale * max(0.1, 1 - dt * 0.9)
            item[1], item[2] = v, life
            alive.append(item)
        self.items = alive

    def clear(self):
        for item in self.items:
            destroy(item[0])
        self.items = []


def box(parent, pos, scale, color_name, alpha=1.0, **kw):
    """Convenience cube with palette color."""
    if _shader is not None:
        kw.setdefault("shader", _shader)
    sc = Vec3(scale, scale, scale) if isinstance(scale, (int, float)) else Vec3(*scale)
    return Entity(parent=parent, model="cube", position=Vec3(*pos), scale=sc,
                  color=col(color_name, alpha), **kw)


def ball(parent, pos, scale, color_name, alpha=1.0, **kw):
    if _shader is not None:
        kw.setdefault("shader", _shader)
    return Entity(parent=parent, model="sphere", position=Vec3(*pos), scale=scale,
                  color=col(color_name, alpha), **kw)


def lerp_toward(current, target, rate, dt):
    """Frame-rate independent smoothing."""
    return current + (target - current) * min(1.0, rate * dt)

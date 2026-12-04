"""A headless stand-in for the parts of Ursina that IT ARCADE uses.

PURPOSE: the build/test environment has no Ursina, Panda3D or display. This stub lets
the *entire* application (menu, every game, HUDs, pause, results, save system) run
through scripted UI interaction so that Python-level bugs (typos, wrong attribute
names, bad logic, crashes in update loops) are caught.

LIMITS: it does NOT render, so it cannot validate real Ursina API behaviour, visual
layout, shaders, collisions against real geometry, audio, or performance. It is a
smoke-test harness, not a substitute for running the game on a real machine.

Reading an attribute that real Ursina Entities do not have raises AttributeError.
"""
import math
import sys
import types
from collections import defaultdict

REGISTRY = []          # live entities, creation order
BUTTONS = []


class Vec3:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=None, z=None):
        if isinstance(x, (tuple, list, Vec3)):
            t = list(x) + [0.0, 0.0, 0.0]
            x, y, z = t[0], t[1], t[2]
        elif y is None and z is None:
            y = z = x
        self.x, self.y, self.z = float(x), float(y or 0.0), float(z or 0.0)

    def __iter__(self):
        return iter((self.x, self.y, self.z))

    def __getitem__(self, i):
        return (self.x, self.y, self.z)[i]

    def __len__(self):
        return 3

    def __add__(self, o):
        o = _v(o)
        return Vec3(self.x + o.x, self.y + o.y, self.z + o.z)

    __radd__ = __add__

    def __sub__(self, o):
        o = _v(o)
        return Vec3(self.x - o.x, self.y - o.y, self.z - o.z)

    def __neg__(self):
        return Vec3(-self.x, -self.y, -self.z)

    def __mul__(self, o):
        if isinstance(o, (int, float)):
            return Vec3(self.x * o, self.y * o, self.z * o)
        o = _v(o)
        return Vec3(self.x * o.x, self.y * o.y, self.z * o.z)

    __rmul__ = __mul__

    def __truediv__(self, o):
        return Vec3(self.x / o, self.y / o, self.z / o)

    def length(self):
        return math.sqrt(self.x ** 2 + self.y ** 2 + self.z ** 2)

    def normalized(self):
        l = self.length()
        return Vec3(self.x / l, self.y / l, self.z / l) if l else Vec3(0, 0, 0)

    def __repr__(self):
        return f"Vec3({self.x:.2f},{self.y:.2f},{self.z:.2f})"


def Vec2(x=0.0, y=0.0):
    return Vec3(x, y, 0.0)


def _v(o):
    if isinstance(o, Vec3):
        return o
    if isinstance(o, (int, float)):
        return Vec3(o, o, o)
    return Vec3(*o)


def distance(a, b):
    return (_v(a) - _v(b)).length()


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


class Color(tuple):
    pass


class _ColorMod:
    def hex(self, s):
        return Color((s,))

    def rgba(self, r, g, b, a):
        return Color((r, g, b, a))

    def __getattr__(self, name):
        return Color((name,))


color = _ColorMod()


class _Time:
    dt = 0.016


time = _Time()


class Entity:
    def __init__(self, **kw):
        self.children = []
        self.parent = None
        self.destroyed = False
        self.enabled = True
        self.visible = True
        self.name = "entity"
        self.model = None
        self.texture = None
        self.color = Color(("white",))
        self.collider = None
        self.shader = None
        self.origin = Vec3(0, 0, 0)
        self.billboard = False
        self.position = Vec3(0, 0, 0)
        self.rotation = Vec3(0, 0, 0)
        self.scale = Vec3(1, 1, 1)
        self.on_click = None
        self.eternal = False
        for k, v in kw.items():
            setattr(self, k, v)
        REGISTRY.append(self)

    # --- hierarchy -----------------------------------------------------------
    def __setattr__(self, name, value):
        if name == "parent":
            old = self.__dict__.get("parent")
            if old is not None and self in old.children:
                old.children.remove(self)
            if value is not None and hasattr(value, "children"):
                value.children.append(self)
        elif name in ("position", "rotation"):
            value = _v(value)
        elif name == "scale":
            value = _v(value)
        elif name == "origin":
            value = _v(value)
        object.__setattr__(self, name, value)

    # --- component accessors ---------------------------------------------------
    def _axis(attr, i):
        def g(self):
            return getattr(self, attr)[i]

        def s(self, val):
            v = list(getattr(self, attr))
            v[i] = val
            object.__setattr__(self, attr, Vec3(*v))
        return property(g, s)

    x = _axis("position", 0)
    y = _axis("position", 1)
    z = _axis("position", 2)
    rotation_x = _axis("rotation", 0)
    rotation_y = _axis("rotation", 1)
    rotation_z = _axis("rotation", 2)
    scale_x = _axis("scale", 0)
    scale_y = _axis("scale", 1)
    scale_z = _axis("scale", 2)

    @property
    def world_position(self):
        p = self.position
        e = self.__dict__.get("parent")
        while e is not None and hasattr(e, "position") and e is not scene:
            p = p + e.position
            e = e.__dict__.get("parent")
        return p

    world_x = property(lambda s: s.world_position.x)
    world_y = property(lambda s: s.world_position.y)
    world_z = property(lambda s: s.world_position.z)
    world_rotation = property(lambda s: s.rotation)
    world_scale = property(lambda s: s.scale)

    @property
    def forward(self):
        a = math.radians(self.rotation_y)
        return Vec3(math.sin(a), 0, math.cos(a))

    @property
    def back(self):
        return -self.forward

    @property
    def right(self):
        a = math.radians(self.rotation_y)
        return Vec3(math.cos(a), 0, -math.sin(a))

    @property
    def left(self):
        return -self.right

    up = property(lambda s: Vec3(0, 1, 0))
    down = property(lambda s: Vec3(0, -1, 0))

    @property
    def hovered(self):
        return False

    # --- behaviour -----------------------------------------------------------
    def look_at(self, target, axis=None):
        pass

    def intersects(self, *a, **k):
        return types.SimpleNamespace(hit=False, entity=None, entities=[], point=Vec3(0, 0, 0))

    def isEmpty(self):
        return self.destroyed

    def animate_position(self, *a, **k):
        pass

    animate_scale = animate_color = animate_rotation = animate = fade_out = animate_position

    def __repr__(self):
        return f"<{type(self).__name__} {self.name}>"


class Mesh:
    def __init__(self, vertices=None, triangles=None, **kw):
        self.vertices = vertices or []
        self.triangles = triangles or []
        for key, value in kw.items():
            setattr(self, key, value)


class Text(Entity):
    def __init__(self, text="", **kw):
        kw.setdefault("text", text)
        super().__init__(**kw)
        self.name = "text"
        self.wordwrap = 0

    @staticmethod
    def get_width(string, font=None):
        return 0.012 * len(string)

    size = 0.025


class Button(Entity):
    def __init__(self, text="", **kw):
        kw.setdefault("highlight_color", Color(("hl",)))
        kw.setdefault("pressed_color", Color(("pr",)))
        super().__init__(**kw)
        self.name = "button"
        BUTTONS.append(self)


class _Cam(Entity):
    def __init__(self):
        super().__init__()
        self.fov = 90
        self.ui = Entity()
        self.ui.name = "camera.ui"
        self.aspect_ratio = 16 / 9


camera = _Cam()
scene = Entity()
scene.name = "scene"
scene.fog_density = 0
scene.fog_color = None


class _Mouse:
    locked = False
    visible = True
    velocity = Vec3(0, 0, 0)
    position = Vec3(0, 0, 0)
    x = y = 0.0
    hovered_entity = None
    left = right = False
    enabled = True


mouse = _Mouse()
held_keys = defaultdict(int)


class _Window:
    color = Color(("bg",))
    size = (1280, 720)
    fullscreen = False
    aspect_ratio = 16 / 9
    exit_button = types.SimpleNamespace(visible=True, enabled=True)
    fps_counter = types.SimpleNamespace(enabled=True)
    cog_button = types.SimpleNamespace(enabled=True)
    borderless = False


window = _Window()


class _App:
    quit_called = False
    asset_folder = None
    base = None   # no audio loader: AudioManager runs silent

    def quit(self):
        self.quit_called = True


application = _App()


def destroy(e, delay=0):
    if e is None or getattr(e, "destroyed", False):
        return
    for c in list(e.children):
        destroy(c)
    e.destroyed = True
    e.enabled = False
    p = e.__dict__.get("parent")
    if p is not None and e in p.children:
        p.children.remove(e)
    if e in REGISTRY:
        REGISTRY.remove(e)
    if e in BUTTONS:
        BUTTONS.remove(e)


def invoke(func, *a, delay=0, **k):
    func(*a, **k)


class Ursina:
    def __init__(self, **kw):
        pass

    def run(self):
        pass


def Sky(**kw):
    return Entity(**kw)


# --- submodules --------------------------------------------------------------
lights = types.ModuleType("ursina.lights")
lights.DirectionalLight = lambda **kw: Entity(**kw)
lights.AmbientLight = lambda **kw: Entity(**kw)
shaders = types.ModuleType("ursina.shaders")
shaders.lit_with_shadows_shader = "lit_shadows"
shaders.basic_lighting_shader = "basic_lit"


def install():
    mod = sys.modules.setdefault("ursina", types.ModuleType("ursina"))
    for k, v in globals().items():
        if not k.startswith("_") or k in ("_v",):
            setattr(mod, k, v)
    mod.lights = lights
    mod.shaders = shaders
    sys.modules["ursina.lights"] = lights
    sys.modules["ursina.shaders"] = shaders
    return mod


# --- harness helpers -----------------------------------------------------------
def reset_world():
    for e in list(REGISTRY):
        if e not in (camera, camera.ui, scene):
            destroy(e)
    BUTTONS.clear()


def step(frames=1, dt=0.016):
    """Run update() on every enabled entity, like Ursina's main loop."""
    time.dt = dt
    for _ in range(frames):
        for e in list(REGISTRY):
            if e.destroyed or not _active(e):
                continue
            up = getattr(type(e), "update", None)
            if up is not None:
                e.update()


def _active(e):
    while e is not None:
        if not getattr(e, "enabled", True):
            return False
        e = e.__dict__.get("parent")
    return True


def press(key):
    for e in list(REGISTRY):
        if e.destroyed or not _active(e):
            continue
        if getattr(type(e), "input", None) is not None:
            e.input(key)


def all_texts():
    return [e for e in REGISTRY if isinstance(e, Text) and _active(e) and not e.destroyed]


def screen_text():
    return "\n".join(str(t.text) for t in all_texts())


def click(label_substring):
    """Click the (enabled) button whose overlaid label contains the text."""
    cands = [t for t in all_texts() if label_substring.lower() in str(t.text).lower()]
    for t in cands:
        for b in BUTTONS:
            if _active(b) and not b.destroyed and abs(b.x - t.x) < 1e-6 and abs(b.y - t.y) < 1e-6 \
                    and b.parent is t.parent:
                b.on_click()
                return True
    raise AssertionError(f"no clickable button labelled {label_substring!r}; "
                         f"visible: {[str(t.text)[:30] for t in all_texts()][:40]}")

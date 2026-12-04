"""Shared UI design system built on Ursina's camera.ui.

Everything visual in menus and HUDs goes through these helpers so all nine games
share one look: dark navy glass panels, cyan/purple neon borders, white text.

Layering in camera.ui: a LOWER z draws in FRONT. Conventions used here:
    border 0.30 | panel 0.20 | decoration 0.10 | button 0.00 | label -0.10
"""
import math
import textwrap

from ursina import Button, Entity, Mesh, Text, Vec2, Vec3, camera, color, destroy, time as utime, window

from config import PALETTE

Z_BORDER, Z_PANEL, Z_DECOR, Z_BUTTON, Z_LABEL = 0.30, 0.20, 0.10, 0.0, -0.10
_color_cache = {}


def col(name_or_hex, alpha=1.0):
    """PALETTE key or '#rrggbb' -> Ursina color, with alpha."""
    hx = PALETTE.get(name_or_hex, name_or_hex)
    key = (hx, round(alpha, 3))
    if key not in _color_cache:
        value = hx.lstrip("#")
        rgb = tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))
        _color_cache[key] = color.rgba(*rgb, key[1])
    return _color_cache[key]


def ui_root():
    """A full-screen container that shrinks uniformly on narrow windows."""
    try:
        s = min(1.0, window.aspect_ratio / (16 / 9))
    except Exception:
        s = 1.0
    return Entity(parent=camera.ui, scale=(s, s, 1))


def _heart_model():
    count = 48
    outline = []
    for i in range(count):
        angle = math.tau * i / count
        x = 16 * math.sin(angle) ** 3
        y = (13 * math.cos(angle) - 5 * math.cos(2 * angle)
             - 2 * math.cos(3 * angle) - math.cos(4 * angle))
        outline.append((x, y))

    min_x, max_x = min(x for x, _ in outline), max(x for x, _ in outline)
    min_y, max_y = min(y for _, y in outline), max(y for _, y in outline)
    outline = [((x - (min_x + max_x) / 2) / (max_x - min_x),
                (y - (min_y + max_y) / 2) / (max_y - min_y)) for x, y in outline]
    area = sum(outline[i][0] * outline[(i + 1) % count][1]
               - outline[(i + 1) % count][0] * outline[i][1] for i in range(count))

    depth = 0.12
    vertices = ([(x, y, depth / 2) for x, y in outline]
                + [(x, y, -depth / 2) for x, y in outline]
                + [(0, 0, depth / 2), (0, 0, -depth / 2)])
    front_center, back_center = 2 * count, 2 * count + 1
    triangles = []
    for i in range(count):
        nxt = (i + 1) % count
        if area > 0:
            triangles.extend(((front_center, i, nxt), (back_center, nxt + count, i + count),
                              (i, i + count, nxt + count), (i, nxt + count, nxt)))
        else:
            triangles.extend(((front_center, nxt, i), (back_center, i + count, nxt + count),
                              (i, nxt + count, i + count), (i, nxt, nxt + count)))
    return Mesh(vertices=vertices, triangles=triangles)


class HeartIcon(Entity):
    """Rotating 3D heart used for remaining-life indicators."""

    def __init__(self, parent, x, y, size=0.04, z=0.05):
        super().__init__(parent=parent, model=_heart_model(), position=Vec3(x, y, z), scale=size)
        self.alive = True
        self.set_alive(True)

    def set_alive(self, alive):
        self.alive = bool(alive)
        self.color = col("danger", 1.0) if self.alive else col("muted", 0.35)

    def update(self):
        self.rotation_y = (self.rotation_y + 120 * utime.dt) % 360


def wrap(text, width_units, scale=1.0):
    """Word-wrap `text` to a panel width (screen units). Keeps explicit newlines."""
    chars = max(8, int(width_units / (0.0122 * scale)))
    lines = []
    for para in str(text).split("\n"):
        lines.extend(textwrap.wrap(para, chars) or [""])
    return "\n".join(lines)


def panel(parent, x, y, w, h, fill="panel", border="cyan", alpha=0.88, border_alpha=0.9, bw=0.004):
    """Glass panel with a glowing border. Returns the fill entity."""
    if border:
        Entity(parent=parent, model="quad", position=Vec3(x, y, Z_BORDER),
               scale=(w + bw * 2, h + bw * 2), color=col(border, border_alpha))
    return Entity(parent=parent, model="quad", position=Vec3(x, y, Z_PANEL),
                  scale=(w, h), color=col(fill, alpha))


def label(parent, text, x, y, scale=1.0, color_name="text", origin=(0, 0), wrap_width=None):
    if wrap_width:
        text = wrap(text, wrap_width, scale)
    return Text(text=str(text), parent=parent, position=Vec3(x, y, Z_LABEL),
                origin=origin, scale=scale, color=col(color_name))


def button(parent, text, x, y, w=0.28, h=0.06, on_click=None, fill="panel_hi",
           border_color="cyan", text_scale=1.0, text_color="text", fill_alpha=0.95):
    """Clickable button with aligned label and tactile hover / pressed feedback."""
    accent = border_color or "cyan"
    shadow = Entity(parent=parent, model="quad", position=Vec3(x, y - 0.004, Z_BORDER + 0.01),
                    scale=(w + 0.012, h + 0.012), color=col("bg", 0.8))
    frame = None
    if border_color:
        frame = Entity(parent=parent, model="quad", position=Vec3(x, y, Z_BORDER),
                       scale=(w + 0.006, h + 0.006), color=col(border_color, 0.9))
    b = Button(parent=parent, model="quad", position=Vec3(x, y, Z_BUTTON), scale=(w, h),
               color=col(fill, fill_alpha), highlight_color=col(accent, fill_alpha),
               pressed_color=col("bg", fill_alpha))
    b.on_click = on_click if on_click else (lambda: None)
    lab = Text(text=text, parent=parent, position=Vec3(x, y, Z_LABEL), origin=(0, 0),
               scale=text_scale, color=col(text_color))

    base_scales = (b.scale, lab.scale, shadow.scale)
    if frame:
        base_scales += (frame.scale,)

    def set_hovered(hovered):
        scale = 1.04 if hovered else 1.0
        b.animate_scale(base_scales[0] * scale, duration=0.12)
        lab.animate_scale(base_scales[1] * scale, duration=0.12)
        shadow.animate_scale(base_scales[2] * scale, duration=0.12)
        if frame:
            frame.animate_scale(base_scales[3] * scale, duration=0.12)
            frame.color = col(accent, 1.0 if hovered else 0.9)

    previous_enter = getattr(b, "on_mouse_enter", None)
    previous_exit = getattr(b, "on_mouse_exit", None)

    def on_mouse_enter():
        if b.isEmpty():
            return
        if previous_enter:
            previous_enter()
        set_hovered(True)

    def on_mouse_exit():
        if b.isEmpty():
            return
        if previous_exit:
            previous_exit()
        set_hovered(False)

    b.on_mouse_enter = on_mouse_enter
    b.on_mouse_exit = on_mouse_exit
    return b, lab


def bar(parent, x, y, w, h, fraction, fill="cyan", back="bg"):
    """Left-anchored progress bar. Returns an updater function(fraction)."""
    Entity(parent=parent, model="quad", position=Vec3(x, y, Z_DECOR + 0.02), scale=(w, h),
           color=col(back, 0.9))
    fg = Entity(parent=parent, model="quad", origin=(-0.5, 0), position=Vec3(x - w / 2, y, Z_DECOR),
                scale=(max(0.0001, w * fraction), h), color=col(fill, 0.95))

    def update(frac):
        fg.scale_x = max(0.0001, w * max(0.0, min(1.0, frac)))
    return update


def clear(container):
    """Destroy every child of a UI container but keep the container itself."""
    for c in list(container.children):
        destroy(c)


def format_time(seconds):
    seconds = int(max(0, seconds))
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


class ToastManager(Entity):
    """Achievement / info notifications that slide in, wait and fade out."""

    def __init__(self):
        super().__init__(parent=camera.ui)
        self.queue = []
        self.active = None

    def push(self, title, body, accent="gold"):
        self.queue.append((title, body, accent))

    def update(self):
        from ursina import time as utime
        dt = utime.dt
        if self.active is None and self.queue:
            title, body, accent = self.queue.pop(0)
            holder = Entity(parent=self, position=Vec3(0.55, 0.52, -0.5))
            panel(holder, 0, 0, 0.62, 0.11, fill="bg2", border=accent, alpha=0.95)
            label(holder, title, -0.28, 0.025, 0.9, accent, origin=(-0.5, 0))
            label(holder, body, -0.28, -0.015, 0.75, "text", origin=(-0.5, 0), wrap_width=0.56)
            self.active = [holder, 0.0]
        if self.active:
            holder, t = self.active
            t += dt
            self.active[1] = t
            target_y = 0.43 if t < 3.6 else 0.60
            holder.y += (target_y - holder.y) * min(1.0, dt * 8)
            if t > 4.2:
                destroy(holder)
                self.active = None

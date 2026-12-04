"""Settings panel used by both the main menu and every game's pause menu."""
from ursina import Entity, Vec3, window

from core.ui_manager import button, label, panel


class SettingsScreen:
    def __init__(self, parent, arcade, on_close):
        self.arcade = arcade
        self.settings = arcade.settings
        self.on_close = on_close
        # Bring forward (z=-2) so main menu elements never bleed through or steal clicks
        self.container = Entity(parent=parent, position=Vec3(0, 0, -2.0))
        self.value_labels = {}
        self._build()

    # -- value formatting ------------------------------------------------
    def _text(self, key):
        s = self.settings
        if key in ("master_volume", "music_volume", "sfx_volume"):
            return f"{int(round(s.get(key) * 100))}%"
        if key == "camera_sensitivity":
            return f"{s.get(key):.1f}x"
        if key == "fullscreen":
            return "FULLSCREEN" if s.get(key) else "WINDOWED"
        if key == "resolution":
            w, h = s.get(key)
            return f"{w} x {h}"
        return str(s.get(key))

    def _refresh(self):
        for key, lab in self.value_labels.items():
            lab.text = self._text(key)

    def _change(self, key, delta):
        s = self.settings
        if key in ("master_volume", "music_volume", "sfx_volume"):
            s.set(key, round(s.get(key) + delta, 2))
            self.arcade.audio.refresh_volumes()
        elif key == "camera_sensitivity":
            s.set(key, round(s.get(key) + delta * 2, 2))
        elif key == "fullscreen":
            s.set(key, not s.get(key))
            s.apply_to_window(window)
        elif key == "resolution":
            s.cycle_resolution(1 if delta >= 0 else -1)
            s.apply_to_window(window)
        elif key == "graphics_quality":
            s.cycle_quality(1 if delta >= 0 else -1)
            from core.fx import configure_shading
            configure_shading(s.quality_index)
        self.arcade.audio.play("click")
        self._refresh()

    def _build(self):
        c = self.container
        # Full-screen dark backdrop + solid modal card
        panel(c, 0, 0, 2.0, 1.2, fill="bg", alpha=0.88)
        panel(c, 0, 0, 0.94, 0.84, fill="bg2", border="purple", alpha=1.0)

        label(c, "SETTINGS", 0, 0.34, 1.8, "cyan")
        rows = [
            ("MASTER VOLUME", "master_volume", 0.05),
            ("MUSIC VOLUME", "music_volume", 0.05),
            ("SOUND EFFECTS", "sfx_volume", 0.05),
            ("DISPLAY MODE", "fullscreen", 1),
            ("RESOLUTION", "resolution", 1),
            ("GRAPHICS QUALITY", "graphics_quality", 1),
            ("CAMERA SENSITIVITY", "camera_sensitivity", 0.1),
        ]
        y = 0.23
        for title, key, step in rows:
            label(c, title, -0.42, y, 0.92, "muted", origin=(-0.5, 0))
            button(c, "-", 0.03, y, 0.055, 0.048, on_click=lambda k=key, s=step: self._change(k, -s))
            self.value_labels[key] = label(c, self._text(key), 0.21, y, 0.92, "text")
            button(c, "+", 0.39, y, 0.055, 0.048, on_click=lambda k=key, s=step: self._change(k, s))
            y -= 0.078

        label(c, "Changes are saved automatically.", 0, -0.30, 0.78, "muted")
        button(c, "BACK", 0, -0.365, 0.28, 0.055, on_click=self.close)

    def close(self):
        cb = self.on_close
        self.destroy()
        if cb:
            cb()

    def destroy(self):
        from ursina import destroy
        destroy(self.container)

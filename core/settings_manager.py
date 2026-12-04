"""Persisted user settings with validation. Engine application lives in apply_to_window."""
from config import DEFAULT_SETTINGS, GRAPHICS_LEVELS, RESOLUTIONS


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


class SettingsManager:
    FILE = "settings.json"

    def __init__(self, save_manager):
        self.save_manager = save_manager
        self.data = self._sanitize(save_manager.load(self.FILE, DEFAULT_SETTINGS))

    @staticmethod
    def _sanitize(d):
        d["master_volume"] = _clamp(float(d["master_volume"]), 0.0, 1.0)
        d["music_volume"] = _clamp(float(d["music_volume"]), 0.0, 1.0)
        d["sfx_volume"] = _clamp(float(d["sfx_volume"]), 0.0, 1.0)
        d["camera_sensitivity"] = _clamp(float(d["camera_sensitivity"]), 0.2, 3.0)
        if d["graphics_quality"] not in GRAPHICS_LEVELS:
            d["graphics_quality"] = "Medium"
        res = d.get("resolution")
        if not (isinstance(res, list) and len(res) == 2 and tuple(res) in RESOLUTIONS):
            d["resolution"] = list(DEFAULT_SETTINGS["resolution"])
        return d

    def get(self, key):
        return self.data[key]

    def set(self, key, value):
        self.data[key] = value
        self.data = self._sanitize(self.data)
        self.save()

    def save(self):
        return self.save_manager.save(self.FILE, self.data)

    # derived values
    @property
    def effective_music(self):
        return self.data["master_volume"] * self.data["music_volume"]

    @property
    def effective_sfx(self):
        return self.data["master_volume"] * self.data["sfx_volume"]

    @property
    def quality_index(self):
        return GRAPHICS_LEVELS.index(self.data["graphics_quality"])

    @property
    def particle_scale(self):
        """Particle budget multiplier by graphics quality."""
        return (0.3, 0.6, 1.0)[self.quality_index]

    def cycle_resolution(self, step=1):
        cur = tuple(self.data["resolution"])
        idx = RESOLUTIONS.index(cur) if cur in RESOLUTIONS else 0
        self.set("resolution", list(RESOLUTIONS[(idx + step) % len(RESOLUTIONS)]))

    def cycle_quality(self, step=1):
        self.set("graphics_quality",
                 GRAPHICS_LEVELS[(self.quality_index + step) % len(GRAPHICS_LEVELS)])

    def apply_to_window(self, window):
        """Apply fullscreen/resolution to an Ursina window. Never raises."""
        try:
            w, h = self.data["resolution"]
            window.size = (w, h)
            window.fullscreen = bool(self.data["fullscreen"])
        except Exception as exc:  # pragma: no cover - engine specific
            print(f"[settings] could not apply window settings: {exc}")

"""Audio: procedurally generated sounds/music (original, license-free) + playback.

Sound files are synthesised on first run with the stdlib `wave` module, so there
are never broken asset references. Playback goes through Panda3D's loader and is
wrapped so a machine without audio hardware simply runs silent.
"""
import math
import random
import struct
import wave

from config import MUSIC_DIR, SOUNDS_DIR

RATE = 22050


def _write_wav(path, samples):
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32000))
                               for s in samples))


def _tone(freq, dur, vol=0.5, shape="sine", decay=4.0, slide=0.0):
    n = int(RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / RATE
        f = freq + slide * t
        phase += 2 * math.pi * f / RATE
        if shape == "square":
            s = 1.0 if math.sin(phase) >= 0 else -1.0
            s *= 0.6
        elif shape == "noise":
            s = random.uniform(-1, 1)
        elif shape == "saw":
            s = ((phase / math.pi) % 2) - 1
            s *= 0.7
        else:
            s = math.sin(phase)
        env = math.exp(-decay * t / max(dur, 0.01))
        attack = min(1.0, i / (RATE * 0.005))
        out.append(s * vol * env * attack)
    return out


def _seq(notes, dur, **kw):
    out = []
    for f in notes:
        out += _tone(f, dur, **kw) if f else [0.0] * int(RATE * dur)
    return out


SFX_BUILDERS = {
    "click": lambda: _tone(880, 0.06, 0.4, "square", 6),
    "confirm": lambda: _seq([660, 880], 0.08, vol=0.4),
    "correct": lambda: _seq([523, 659, 784], 0.09, vol=0.45),
    "wrong": lambda: _tone(160, 0.25, 0.5, "saw", 3, slide=-60),
    "capture": lambda: _tone(400, 0.18, 0.5, "sine", 5, slide=900),
    "swing": lambda: _tone(300, 0.12, 0.3, "noise", 8),
    "hit": lambda: _tone(120, 0.15, 0.6, "noise", 7),
    "place": lambda: _tone(300, 0.1, 0.5, "square", 8, slide=200),
    "alarm": lambda: _seq([880, 660, 880, 660], 0.1, vol=0.4, shape="square"),
    "unlock": lambda: _seq([523, 659, 784, 1047], 0.1, vol=0.45),
    "levelup": lambda: _seq([392, 494, 587, 784, 988], 0.11, vol=0.45),
    "gameover": lambda: _seq([392, 330, 262, 196], 0.18, vol=0.45, shape="saw"),
    "type": lambda: _tone(1200, 0.02, 0.2, "square", 10),
}

# name -> (root note Hz, scale steps, tempo seconds per note, waveform)
MUSIC_THEMES = {
    "menu": (220.0, [0, 3, 7, 10, 12, 10, 7, 3], 0.30, "sine"),
    "bug_hunter": (196.0, [0, 7, 12, 7, 0, 5, 12, 5], 0.20, "saw"),
    "phishing_detective": (174.6, [0, 3, 7, 3, 0, 3, 8, 3], 0.32, "sine"),
    "hardware_hero": (261.6, [0, 4, 7, 12, 7, 4, 0, 7], 0.24, "square"),
    "digital_shield": (146.8, [0, 0, 7, 0, 5, 0, 8, 7], 0.22, "saw"),
    "password_master": (164.8, [0, 7, 3, 10, 0, 7, 3, 12], 0.36, "sine"),
    "packet_delivery": (233.1, [0, 4, 7, 11, 12, 11, 7, 4], 0.18, "square"),
    "java_debugger": (207.7, [0, 2, 7, 9, 7, 2, 0, 12], 0.26, "sine"),
    "it_word_rain": (246.9, [0, 4, 7, 4, 9, 7, 4, 2], 0.21, "square"),
    "code_runner": (277.2, [0, 4, 7, 12, 9, 7, 4, 7], 0.17, "square"),
}


def build_music(theme):
    root, steps, tempo, shape = MUSIC_THEMES.get(theme, MUSIC_THEMES["menu"])
    notes = []
    for _ in range(2):
        for s in steps:
            notes.append(root * (2 ** (s / 12.0)))
    out = []
    for f in notes:
        out += _tone(f, tempo, 0.18, shape, 2.0)
    return out


def generate_all_assets(force=False):
    """Create every sound/music file that does not exist yet. Returns count created."""
    created = 0
    for name, builder in SFX_BUILDERS.items():
        p = SOUNDS_DIR / f"{name}.wav"
        if force or not p.exists():
            _write_wav(p, builder())
            created += 1
    for theme in MUSIC_THEMES:
        p = MUSIC_DIR / f"{theme}.wav"
        if force or not p.exists():
            _write_wav(p, build_music(theme))
            created += 1
    return created


class AudioManager:
    def __init__(self, settings):
        self.settings = settings
        self.enabled = False
        self._loader = None
        self._sfx = {}
        self._music = None
        self._music_name = None
        generate_all_assets()
        try:
            from ursina import application
            self._loader = application.base.loader
            self.enabled = self._loader is not None
        except Exception as exc:  # no engine / no audio device
            print(f"[audio] disabled: {exc}")

    def _load(self, path):
        from panda3d.core import Filename
        return self._loader.loadSfx(Filename.fromOsSpecific(str(path)))

    def play(self, name):
        if not self.enabled:
            return
        try:
            snd = self._sfx.get(name)
            if snd is None:
                snd = self._load(SOUNDS_DIR / f"{name}.wav")
                self._sfx[name] = snd
            snd.setVolume(self.settings.effective_sfx)
            snd.play()
        except Exception as exc:
            print(f"[audio] sfx '{name}' failed: {exc}")

    def play_music(self, theme):
        if not self.enabled or theme == self._music_name:
            return
        self.stop_music()
        try:
            self._music = self._load(MUSIC_DIR / f"{theme}.wav")
            self._music.setLoop(True)
            self._music.setVolume(self.settings.effective_music)
            self._music.play()
            self._music_name = theme
        except Exception as exc:
            print(f"[audio] music '{theme}' failed: {exc}")

    def stop_music(self):
        if self._music is not None:
            try:
                self._music.stop()
            except Exception:
                pass
        self._music = None
        self._music_name = None

    def refresh_volumes(self):
        if self._music is not None:
            try:
                self._music.setVolume(self.settings.effective_music)
            except Exception:
                pass

    def shutdown(self):
        self.stop_music()
        self._sfx.clear()

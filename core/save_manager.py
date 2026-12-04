"""Safe JSON persistence: atomic writes, corruption recovery, default merging."""
import copy
import json
import os
import tempfile
import time
from pathlib import Path


def merge_defaults(data, defaults):
    """Return data with any missing keys filled from defaults (recursively).

    Keys whose default is a dict are merged; wrong-typed values are replaced by
    the default so a hand-edited or damaged file can never crash the app.
    """
    if not isinstance(data, dict):
        return copy.deepcopy(defaults)
    out = {}
    for key, default in defaults.items():
        if key not in data:
            out[key] = copy.deepcopy(default)
        elif isinstance(default, dict):
            out[key] = merge_defaults(data[key], default) if default else (
                data[key] if isinstance(data[key], dict) else {})
        elif isinstance(default, bool):
            out[key] = data[key] if isinstance(data[key], bool) else default
        elif isinstance(default, (int, float)) and not isinstance(default, bool):
            ok = isinstance(data[key], (int, float)) and not isinstance(data[key], bool)
            out[key] = data[key] if ok else default
        elif isinstance(default, list):
            out[key] = data[key] if isinstance(data[key], list) else copy.deepcopy(default)
        elif isinstance(default, str):
            out[key] = data[key] if isinstance(data[key], str) else default
        else:
            out[key] = data[key]
    # keep unknown extra keys (forward compatibility)
    for key, value in data.items():
        out.setdefault(key, value)
    return out


class SaveManager:
    def __init__(self, data_dir):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.warnings = []  # human-readable notes about recovered files

    def path(self, name):
        return self.data_dir / name

    def load(self, name, defaults):
        """Load a JSON file. Missing -> defaults. Corrupt -> back up, defaults."""
        p = self.path(name)
        if not p.exists():
            return copy.deepcopy(defaults)
        try:
            with open(p, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError, ValueError):
            self._quarantine(p)
            return copy.deepcopy(defaults)
        if not isinstance(raw, dict):
            self._quarantine(p)
            return copy.deepcopy(defaults)
        return merge_defaults(raw, defaults)

    def save(self, name, data):
        """Atomic write: temp file + replace, so a crash never half-writes."""
        p = self.path(name)
        fd, tmp = tempfile.mkstemp(dir=str(self.data_dir), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2, sort_keys=True)
            os.replace(tmp, p)
            return True
        except OSError as exc:
            self.warnings.append(f"Could not save {name}: {exc}")
            try:
                os.unlink(tmp)
            except OSError:
                pass
            return False

    def _quarantine(self, p):
        stamp = time.strftime("%Y%m%d-%H%M%S")
        bad = p.with_name(f"{p.name}.corrupt-{stamp}")
        try:
            os.replace(p, bad)
            self.warnings.append(f"{p.name} was unreadable; backed up as {bad.name}")
        except OSError:
            self.warnings.append(f"{p.name} was unreadable and could not be backed up")

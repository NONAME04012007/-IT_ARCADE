"""Loads and instantiates mini-games on demand, inside the single shared engine instance."""
import importlib
import traceback

from config import GAME_REGISTRY


class GameLauncher:
    def __init__(self, arcade):
        self.arcade = arcade
        self._registry = {gid: (mod, cls) for gid, mod, cls in GAME_REGISTRY}

    def launch(self, game_id):
        """Return a ready (not yet opened) game instance, or None on failure."""
        mod_name, cls_name = self._registry[game_id]
        try:
            module = importlib.import_module(mod_name)
            game_cls = getattr(module, cls_name)
            return game_cls(self.arcade)
        except Exception:
            traceback.print_exc()
            return None

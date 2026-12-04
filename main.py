"""IT ARCADE entry point.   Run:  python main.py

One Ursina engine instance hosts the main menu and every mini-game, so the player
never has to close the application to switch games.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from config import APP_TITLE  # noqa: E402


def main():
    try:
        from ursina import Ursina, application, window
    except ImportError:
        print("Ursina is not installed. Run:  pip install -r requirements.txt")
        return 1

    from core.save_manager import SaveManager
    from core.settings_manager import SettingsManager
    from config import DATA_DIR

    first = SettingsManager(SaveManager(DATA_DIR))
    w, h = first.get("resolution")
    fullscreen = first.get("fullscreen")
    app = Ursina(title=APP_TITLE, size=(w, h), fullscreen=fullscreen,
             borderless=False, development_mode=False)
    application.asset_folder = ROOT / "assets"
    try:
        window.exit_button.visible = False
        window.fps_counter.enabled = False
        window.cog_button.enabled = False
    except Exception:
        pass

    from core.arcade_manager import ArcadeManager
    ArcadeManager()
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())

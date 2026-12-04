"""Global configuration and design tokens for IT ARCADE."""
import os
from pathlib import Path

APP_TITLE = "IT ARCADE"
APP_SUBTITLE = "THE ULTIMATE 3D INFORMATION TECHNOLOGY ARCADE"
TAGLINE = "PLAY. LEARN. LEVEL UP IN IT!"
VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
SOUNDS_DIR = ASSETS_DIR / "sounds"
MUSIC_DIR = ASSETS_DIR / "music"
MONO_FONT = "fonts/DejaVuSansMono.ttf"


def _resolve_data_dir():
    """Prefer ./data; fall back to a per-user folder if it is read-only."""
    candidates = []
    if os.environ.get("IT_ARCADE_DATA"):
        candidates.append(Path(os.environ["IT_ARCADE_DATA"]))
    candidates += [BASE_DIR / "data", Path.home() / ".it_arcade"]
    for d in candidates:
        try:
            d.mkdir(parents=True, exist_ok=True)
            probe = d / ".write_test"
            probe.write_text("ok")
            probe.unlink()
            return d
        except OSError:
            continue
    return BASE_DIR / "data"


DATA_DIR = _resolve_data_dir()

# Futuristic cyber-technology palette: navy/midnight, electric blue + cyan, purple neon,
# white text, red reserved for errors and threats.
PALETTE = {
    "bg": "#050b1f", "bg2": "#0a1536", "panel": "#0f1f45", "panel_hi": "#16306a",
    "cyan": "#22d3ee", "blue": "#3b82f6", "purple": "#a855f7",
    "text": "#f5f8ff", "white": "#ffffff", "muted": "#8fa3cc",
    "gold": "#fbbf24", "good": "#34d399", "danger": "#ff4d5e",
}

DIFFICULTIES = ["Beginner", "Intermediate", "Expert"]
LEVELS_PER_GAME = 5
GRAPHICS_LEVELS = ["Low", "Medium", "High"]
RESOLUTIONS = [(1280, 720), (1366, 768), (1600, 900), (1920, 1080)]

DEFAULT_SETTINGS = {
    "version": 1,
    "master_volume": 0.8,
    "music_volume": 0.5,
    "sfx_volume": 0.8,
    "fullscreen": False,
    "resolution": [1280, 720],
    "graphics_quality": "Medium",
    "camera_sensitivity": 1.0,
}

# (game id, module, class) - modules are imported lazily by the launcher.
GAME_REGISTRY = [
    ("bug_hunter", "games.bug_hunter.main", "BugHunterGame"),
    ("phishing_detective", "games.phishing_detective.main", "PhishingDetectiveGame"),
    ("hardware_hero", "games.hardware_hero.main", "HardwareHeroGame"),
    ("digital_shield", "games.digital_shield.main", "DigitalShieldGame"),
    ("password_master", "games.password_master.main", "PasswordMasterGame"),
    ("packet_delivery", "games.packet_delivery.main", "PacketDeliveryGame"),
    ("java_debugger", "games.java_debugger.main", "JavaDebuggerGame"),
    ("it_word_rain", "games.it_word_rain.main", "ItWordRainGame"),
    ("code_runner", "games.code_runner.main", "CodeRunnerGame"),
]
GAME_IDS = [g[0] for g in GAME_REGISTRY]

# Menu card data. colors = (border colour, number colour)
GAME_CARDS = {
    "bug_hunter": dict(number=1, title="BUG HUNTER", category="Software Development & Debugging",
                       blurb="Capture glitch bugs across the infected sectors of CyberCore.",
                       colors=("#3b82f6", "#a855f7")),
    "phishing_detective": dict(number=2, title="PHISHING DETECTIVE", category="Cybersecurity & Email",
                               blurb="Inspect emails, expose scams and OPERATION PHANTOM INBOX.",
                               colors=("#ff4d5e", "#22d3ee")),
    "hardware_hero": dict(number=3, title="HARDWARE HERO", category="Computer Hardware",
                          blurb="Identify, match and assemble parts to rebuild TECH CITY.",
                          colors=("#34d399", "#22d3ee")),
    "digital_shield": dict(number=4, title="DIGITAL SHIELD", category="Network Protection",
                           blurb="Tower defense plus firewall decisions to guard the network.",
                           colors=("#22d3ee", "#3b82f6")),
    "password_master": dict(number=5, title="PASSWORD MASTER", category="Information Security",
                            blurb="Crack the Infinity Vault with password and login knowledge.",
                            colors=("#fbbf24", "#3b82f6")),
    "packet_delivery": dict(number=6, title="PACKET DELIVERY", category="Computer Networking",
                            blurb="Route data packets through a living 3D network.",
                            colors=("#22d3ee", "#a855f7")),
    "java_debugger": dict(number=7, title="JAVA DEBUGGER", category="Programming (Java)",
                          blurb="Fix real Java code in an editor compiled by the JDK.",
                          colors=("#a855f7", "#22d3ee")),
    "it_word_rain": dict(number=8, title="IT WORD RAIN", category="Information Technology / Typing",
                         blurb="Type falling IT words before they hit the bottom.",
                         colors=("#22d3ee", "#fbbf24")),
    "code_runner": dict(number=9, title="CODE RUNNER", category="Information Technology / Platformer",
                        blurb="Run, jump and collect IT parts on the way to the finish gate.",
                        colors=("#34d399", "#a855f7")),
}

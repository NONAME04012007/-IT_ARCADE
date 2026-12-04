"""Central coordinator: owns profile, scores, achievements, settings, audio and
the currently active screen (main menu or one mini-game)."""
from ursina import Entity, application, destroy, window

from config import DATA_DIR
from core.achievement_manager import ACHIEVEMENTS, AchievementManager
from core.audio_manager import AudioManager
from core.fx import configure_shading
from core.game_launcher import GameLauncher
from core.navigation import Navigator
from core.player_profile import PlayerProfile
from core.save_manager import SaveManager
from core.score_manager import ScoreManager
from core.settings_manager import SettingsManager
from core.ui_manager import ToastManager, col


class ArcadeManager(Entity):
    def __init__(self):
        super().__init__()
        self.save_manager = SaveManager(DATA_DIR)
        self.settings = SettingsManager(self.save_manager)
        self.profile = PlayerProfile(self.save_manager)
        self.scores = ScoreManager(self.save_manager)
        self.achievements = AchievementManager(self.save_manager)
        self.audio = AudioManager(self.settings)
        self.nav = Navigator()
        self.launcher = GameLauncher(self)
        self.toasts = ToastManager()
        self.menu = None
        self.game = None
        self.settings.apply_to_window(window)
        configure_shading(self.settings.quality_index)
        for w in self.save_manager.warnings:
            self.toasts.push("SAVE FILE NOTICE", w, "danger")
        self.show_menu()

    # ---------------------------------------------------------------- helpers
    @staticmethod
    def achievement_title(ach_id):
        return ACHIEVEMENTS[ach_id][0]

    def request_menu(self):
        self.nav.request_menu()

    def request_game(self, game_id):
        self.nav.request_game(game_id)

    def request_quit(self):
        self.nav.request_quit()

    # ------------------------------------------------------------ screen swaps
    def show_menu(self):
        from core.main_menu import MainMenu
        self._close_current()
        window.color = col("bg")
        self.menu = MainMenu(self)
        self.audio.play_music("menu")

    def _close_current(self):
        if self.game is not None:
            self.game.shutdown()
            self.game = None
        if self.menu is not None:
            self.menu.close()
            self.menu = None

    def _open_game(self, game_id):
        self._close_current()
        game = self.launcher.launch(game_id)
        if game is None:
            self.toasts.push("COULD NOT START GAME", "See the console for details. Returning to the arcade.", "danger")
            self.show_menu()
            return
        self.game = game
        game.open()

    def update(self):
        target = self.nav.pop()
        if target is None:
            return
        if target == Navigator.MENU:
            self.show_menu()
        elif target == Navigator.QUIT:
            self.shutdown()
        else:
            self._open_game(target)

    def shutdown(self):
        self._close_current()
        self.settings.save()
        self.profile.save()
        self.audio.shutdown()
        application.quit()

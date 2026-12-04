"""Shared achievements. Evaluation is pure logic so it can be unit tested."""
import time

from config import GAME_IDS, LEVELS_PER_GAME

ACHIEVEMENTS = {
    "first_mission": ("First Mission", "Complete your first mission (level) in any game."),
    "quick_thinker": ("Quick Thinker", "Complete a challenge within its target time."),
    "it_explorer": ("IT Explorer", "Play every game in the arcade."),
    "perfect_performance": ("Perfect Performance", "Complete a mission without mistakes."),
    "cyber_champion": ("Cyber Champion", "Complete every game in the arcade."),
    "master_programmer": ("Master Programmer", "Complete all Java Debugger stages."),
}

DEFAULT_ACH = {"version": 1, "unlocked": {}}


class AchievementManager:
    FILE = "achievements.json"

    def __init__(self, save_manager):
        self.sm = save_manager
        self.data = save_manager.load(self.FILE, DEFAULT_ACH)
        self.data["unlocked"] = {k: v for k, v in self.data["unlocked"].items()
                                 if k in ACHIEVEMENTS}

    @property
    def unlocked_ids(self):
        return set(self.data["unlocked"])

    @property
    def count(self):
        return len(self.data["unlocked"])

    def is_unlocked(self, ach_id):
        return ach_id in self.data["unlocked"]

    def _unlock(self, ach_id, new):
        if ach_id not in self.data["unlocked"]:
            self.data["unlocked"][ach_id] = time.strftime("%Y-%m-%d %H:%M")
            new.append(ach_id)

    def evaluate_level_result(self, profile, game_id, level, correct, incorrect,
                              time_used, target_time, success):
        """Call after profile.complete_level(). Returns list of newly unlocked ids."""
        new = []
        if success:
            self._unlock("first_mission", new)
            if target_time and time_used <= target_time:
                self._unlock("quick_thinker", new)
            if incorrect == 0 and correct > 0:
                self._unlock("perfect_performance", new)
        if set(GAME_IDS) <= set(profile.data["played_games"]):
            self._unlock("it_explorer", new)
        if set(GAME_IDS) <= set(profile.data["completed_games"]):
            self._unlock("cyber_champion", new)
        java_done = profile.data["completed_levels"].get("java_debugger", [])
        if all(n in java_done for n in range(1, LEVELS_PER_GAME + 1)):
            self._unlock("master_programmer", new)
        if new:
            self.sm.save(self.FILE, self.data)
        return new

    def evaluate_started(self, profile):
        new = []
        if set(GAME_IDS) <= set(profile.data["played_games"]):
            self._unlock("it_explorer", new)
        if new:
            self.sm.save(self.FILE, self.data)
        return new

    def reset_all(self):
        self.data = {"version": 1, "unlocked": {}}
        self.sm.save(self.FILE, self.data)

"""High-score tracking.

Scoring policy (documented in the README):
  * Each game stores the best score ever achieved on each of its 5 levels.
  * A game's best score = sum of its level bests.
  * The total arcade score = sum of all game bests.
Replaying a level can only improve it, and restarting a mini-game never erases
earlier progress, nor can it be farmed by replaying the same easy level.
"""
from config import GAME_IDS, LEVELS_PER_GAME

DEFAULT_SCORES = {"version": 1, "levels": {}}


class ScoreManager:
    FILE = "high_scores.json"

    def __init__(self, save_manager):
        self.sm = save_manager
        self.data = save_manager.load(self.FILE, DEFAULT_SCORES)
        lv = self.data["levels"] if isinstance(self.data["levels"], dict) else {}
        clean = {}
        for g in GAME_IDS:
            per = lv.get(g, {}) if isinstance(lv.get(g, {}), dict) else {}
            clean[g] = {}
            for k, v in per.items():
                if str(k).isdigit() and 1 <= int(k) <= LEVELS_PER_GAME and isinstance(v, int) and v >= 0:
                    clean[g][str(int(k))] = v
        self.data["levels"] = clean

    def record_level(self, game_id, level, score):
        """Store score if it beats the stored best. Returns True on a new best."""
        score = max(0, int(score))
        key = str(level)
        prev = self.data["levels"][game_id].get(key, 0)
        improved = score > prev
        if improved:
            self.data["levels"][game_id][key] = score
            self.sm.save(self.FILE, self.data)
        return improved

    def level_best(self, game_id, level):
        return self.data["levels"][game_id].get(str(level), 0)

    def game_best(self, game_id):
        return sum(self.data["levels"][game_id].values())

    @property
    def total_score(self):
        return sum(self.game_best(g) for g in GAME_IDS)

    def reset_all(self):
        self.data = {"version": 1, "levels": {g: {} for g in GAME_IDS}}
        self.sm.save(self.FILE, self.data)

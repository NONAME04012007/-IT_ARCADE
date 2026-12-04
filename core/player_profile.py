"""Shared player profile: identity, per-game progress, statistics."""
import time

from config import GAME_IDS, LEVELS_PER_GAME

DEFAULT_PROFILE = {
    "version": 1,
    "name": "PLAYER",
    "created": "",
    "games_played": 0,
    "play_time_seconds": 0.0,
    "played_games": [],          # game ids ever started
    "completed_games": [],       # game ids whose 5-level campaign was finished
    "completed_levels": {},      # game_id -> [level numbers]
    "unlocked_levels": {},       # game_id -> highest unlocked level number
    "difficulty": {},            # game_id -> 0..2 preference
    "stats": {},                 # game_id -> {correct, incorrect, hints, runs}
}


class PlayerProfile:
    FILE = "player_profile.json"

    def __init__(self, save_manager):
        self.sm = save_manager
        self.data = save_manager.load(self.FILE, DEFAULT_PROFILE)
        if not self.data["created"]:
            self.data["created"] = time.strftime("%Y-%m-%d")
        self._sanitize()
        self.save()

    def _sanitize(self):
        d = self.data
        d["name"] = (d["name"] or "PLAYER")[:16]
        d["played_games"] = [g for g in d["played_games"] if g in GAME_IDS]
        d["completed_games"] = [g for g in d["completed_games"] if g in GAME_IDS]
        for g in GAME_IDS:
            lv = d["completed_levels"].get(g, [])
            d["completed_levels"][g] = sorted({int(x) for x in lv if isinstance(x, int)
                                               and 1 <= x <= LEVELS_PER_GAME})
            unlocked = d["unlocked_levels"].get(g, 1)
            unlocked = unlocked if isinstance(unlocked, int) else 1
            d["unlocked_levels"][g] = max(1, min(LEVELS_PER_GAME, unlocked))
            diff = d["difficulty"].get(g, 0)
            d["difficulty"][g] = diff if diff in (0, 1, 2) else 0
            st = d["stats"].get(g)
            if not isinstance(st, dict):
                st = {}
            for k in ("correct", "incorrect", "hints", "runs"):
                v = st.get(k, 0)
                st[k] = v if isinstance(v, int) and v >= 0 else 0
            d["stats"][g] = st

    def save(self):
        return self.sm.save(self.FILE, self.data)

    # ---- identity -------------------------------------------------------
    @property
    def name(self):
        return self.data["name"]

    def set_name(self, name):
        name = "".join(ch for ch in name.strip().upper() if ch.isalnum() or ch in " _-")[:16]
        self.data["name"] = name or "PLAYER"
        self.save()

    # ---- progress -------------------------------------------------------
    def mark_started(self, game_id):
        self.data["games_played"] += 1
        if game_id not in self.data["played_games"]:
            self.data["played_games"].append(game_id)
        self.data["stats"][game_id]["runs"] += 1
        self.save()

    def unlocked_level(self, game_id):
        return self.data["unlocked_levels"][game_id]

    def is_level_completed(self, game_id, level):
        return level in self.data["completed_levels"][game_id]

    def complete_level(self, game_id, level):
        """Record a finished level. Returns True if the whole game became completed."""
        done = self.data["completed_levels"][game_id]
        if level not in done:
            done.append(level)
            done.sort()
        if level >= self.data["unlocked_levels"][game_id] and level < LEVELS_PER_GAME:
            self.data["unlocked_levels"][game_id] = level + 1
        newly_done = False
        if len(done) >= LEVELS_PER_GAME and game_id not in self.data["completed_games"]:
            self.data["completed_games"].append(game_id)
            newly_done = True
        self.save()
        return newly_done

    def add_stats(self, game_id, correct, incorrect, hints, seconds):
        st = self.data["stats"][game_id]
        st["correct"] += int(correct)
        st["incorrect"] += int(incorrect)
        st["hints"] += int(hints)
        self.data["play_time_seconds"] += float(seconds)
        self.save()

    def difficulty(self, game_id):
        return self.data["difficulty"][game_id]

    def set_difficulty(self, game_id, idx):
        self.data["difficulty"][game_id] = idx if idx in (0, 1, 2) else 0
        self.save()

    @property
    def games_played(self):
        return self.data["games_played"]

    @property
    def games_completed(self):
        return len(self.data["completed_games"])

    def game_progress(self, game_id):
        """0..1 fraction of a game's levels completed."""
        return len(self.data["completed_levels"][game_id]) / LEVELS_PER_GAME

    @property
    def overall_progress(self):
        return sum(self.game_progress(g) for g in GAME_IDS) / len(GAME_IDS)

    def reset_all(self):
        self.data = self.sm.load("__nonexistent__.json", DEFAULT_PROFILE)
        self.data["created"] = time.strftime("%Y-%m-%d")
        self._sanitize()
        self.save()

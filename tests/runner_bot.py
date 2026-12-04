"""A look-ahead test bot for CODE RUNNER (test tooling only, not used by the game).

It plays the real physics: every few frames it simulates candidate inputs on a cheap clone of the world
and picks one that survives, preferring plain running. If the bot can finish a level, the level is
provably completable with the real controls (run left / right, jump) under the game's own rules."""
from games.code_runner.physics import RunnerWorld

DT = 1.0 / 60.0
FALL_LIMIT = -1.5   # no platform top is below 0, so below this the player is already lost in a pit


def _survives(world, move, jump_first, delay_frames, horizon_frames):
    """Simulate; return (ok, end_px). ok = no life lost / not game over."""
    w = world.clone()
    lives = w.lives
    for f in range(horizon_frames):
        jump = jump_first and f == delay_frames
        w.update(DT, move, jump)
        if w.lives < lives or w.game_over or w.py < FALL_LIMIT:
            return False, w.px
        if w.finished:
            return True, w.px + 1000
    return True, w.px


def choose(world, horizon=48):
    """Return (move, jump) for the next frames."""
    ok, _ = _survives(world, 1, False, 0, horizon)
    if ok:
        return 1, False
    best, best_key = None, None
    for move in (1, 0, -1):
        for delay in (0, 3, 6, 9, 12, 15, 18, 24, 30):
            ok, px = _survives(world, move, True, delay, horizon + 20)
            if ok:
                key = (px, -delay)
                if best_key is None or key > best_key:
                    best, best_key = (move, delay), key
    if best is not None:
        return best[0], best[1] == 0
    # nothing survives the horizon: wait (a moving platform may come around) or keep running
    for move in (0, 1):
        ok, _ = _survives(world, move, False, 0, 30)
        if ok:
            return move, False
    return 1, True


def play(level, difficulty, max_seconds=240.0, plan_every=3):
    """Play a LevelData to the end. Returns the final RunnerWorld."""
    world = RunnerWorld(level, difficulty)
    move, jump_now = 1, False
    frame = 0
    pending_delay = None
    while not (world.finished or world.game_over) and world.t < max_seconds:
        if frame % plan_every == 0:
            move, jump_now = choose(world)
        world.update(DT, move, jump_now)
        jump_now = False
        frame += 1
    return world

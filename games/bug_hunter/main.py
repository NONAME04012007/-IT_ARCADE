"""GAME 01 — BUG HUNTER: third-person 3D capture arcade."""
import math
import random

from ursina import Entity, Vec3, held_keys, mouse

from core.fx import ball, box
from core.game_base import BaseGame
from core.ui_manager import col
from games.bug_hunter import story
from games.bug_hunter.capture_net import NetState
from games.bug_hunter.enemies import BUG_TYPES, Bug, resolve_obstacles
from games.bug_hunter.environment import PALETTES, build_sector, restore_terminal
from games.bug_hunter.missions import LEVELS, SPEED_MULT, MissionTracker
from games.bug_hunter.player import RADIUS, RUN_SPEED, WALK_SPEED, Patch07
from games.bug_hunter.ui import BugHud

CAM_DIST = 9.0
TERMINAL_RANGE = 3.5
FINISH_DELAY = 1.8


class BugHunterGame(BaseGame):
    INFO = story.INFO
    MOUSE_LOCK = True

    def initialize(self):
        self.tracker = None
        self.bugs, self.fragments = [], []
        self.sector = None
        self.lesson_idx = {}

    # ---------------------------------------------------------------- level setup
    def build_level(self, level):
        cfg = LEVELS[level]
        self.tracker = MissionTracker(level, self.difficulty)
        self.arena = cfg["arena"]
        self.setup_environment(PALETTES[level]["sky"], ambient_hex="#8899cc",
                               fog_hex=PALETTES[level]["sky"], fog_range=(40, 140))
        self.sector = build_sector(self.root, level, self.arena, cfg["obstacles"], cfg["terminals"])
        self.player = Patch07((0, 0, -3))
        self.player.parent = self.root
        self.net = NetState()
        self.bugs, self.fragments = [], []
        self.swing_id = 0
        self.spawn_timer = 1.0
        self.yaw, self.pitch = 0.0, 24.0
        self.finishing = False
        self.finish_t = 0.0
        self.reactor_announced = False
        self.hud_extra = BugHud(self.screen)
        self.speed_mult = SPEED_MULT[self.difficulty]
        self._update_camera()
        self.say(self.level_info["brief"], "info", "E.V.A.", 9.0)

    def teardown_level(self):
        self.bugs, self.fragments = [], []

    # ------------------------------------------------------------------- per frame
    def tick(self, dt):
        t = self.tracker
        self._look(dt)
        moving, running = self._move_player(dt)
        self.net.update(dt)
        self.player.animate_frame(dt, moving, running, self.net)
        self._update_camera()
        if not self.finishing:
            self._spawn(dt)
        self._update_bugs(dt)
        if self.state != "playing":
            return
        if self.net.active:
            self._net_hits()
        self._update_fragments(dt)
        self._update_reactor(dt)
        for f in self.sector.animated:
            f(self.time_used)
        self.hud_extra.update(t, self.net)
        self.set_status(f"Escaped bugs: {t.escaped}", "danger" if t.escaped else "muted")
        if self.finishing:
            self.finish_t += dt
            if self.finish_t >= FINISH_DELAY:
                self.complete_level(lesson="", bonus=50)
        elif t.level_complete():
            self.finishing = True
            self.player.celebrate()
            self.sound("levelup")
            self.say("Sector restored! PATCH-07 celebrates.", "good", "E.V.A.", 3.0)

    def handle_key(self, key):
        if key == "space" and not self.finishing and self.net.trigger():
            self.swing_id += 1
            self.player.snap_facing(self.yaw)
            self.player.start_catch()
            self.sound("swing")

    # ---------------------------------------------------------------- player/camera
    def _look(self, dt):
        sens = self.settings.get("camera_sensitivity")
        if mouse.locked:
            self.yaw += mouse.velocity[0] * 60 * sens
            self.pitch -= mouse.velocity[1] * 60 * sens
        self.yaw += (held_keys["e"] - held_keys["q"]) * 90 * sens * dt
        self.pitch = max(8.0, min(55.0, self.pitch))

    def _move_player(self, dt):
        yaw = math.radians(self.yaw)
        fwd = (math.sin(yaw), math.cos(yaw))
        right = (math.cos(yaw), -math.sin(yaw))
        f = held_keys["w"] - held_keys["s"]
        r = held_keys["d"] - held_keys["a"]
        vx, vz = fwd[0] * f + right[0] * r, fwd[1] * f + right[1] * r
        n = math.hypot(vx, vz)
        if n < 1e-6 or self.finishing:
            return False, False
        vx, vz = vx / n, vz / n
        running = bool(held_keys["left shift"] or held_keys["shift"])
        speed = RUN_SPEED if running else WALK_SPEED
        if self.net.phase != "idle":
            speed *= 0.5
        p = self.player
        lim = self.arena - 1.0
        x = max(-lim, min(lim, p.x + vx * speed * dt))
        z = max(-lim, min(lim, p.z + vz * speed * dt))
        p.x, p.z = resolve_obstacles(x, z, RADIUS, self.sector.obstacles)
        if self.net.phase == "idle":
            p.turn_toward(math.degrees(math.atan2(vx, vz)), dt)
        return True, running

    def _update_camera(self):
        from ursina import camera
        yaw, pit = math.radians(self.yaw), math.radians(self.pitch)
        tx, ty, tz = self.player.x, 1.4, self.player.z
        camera.position = Vec3(tx - math.sin(yaw) * math.cos(pit) * CAM_DIST,
                               ty + math.sin(pit) * CAM_DIST,
                               tz - math.cos(yaw) * math.cos(pit) * CAM_DIST)
        camera.rotation = Vec3(self.pitch, self.yaw, 0)

    # ---------------------------------------------------------------------- bugs
    def _alive_counts(self):
        counts = {}
        for b in self.bugs:
            if b.state in ("run", "stunned"):
                counts[b.kind] = counts.get(b.kind, 0) + 1
        return counts

    def _spawn(self, dt):
        self.spawn_timer -= dt
        if self.spawn_timer > 0:
            return
        kind = self.tracker.choose_spawn(self._alive_counts())
        if kind is None:
            self.spawn_timer = 0.5
            return
        self.spawn_timer = self.tracker.spawn_interval * random.uniform(0.8, 1.2)
        open_terms = [tm for tm, prog in zip(self.sector.terminals, self.tracker.terminal_progress)
                      if prog < 2]
        for _ in range(12):
            if open_terms and random.random() < 0.5:      # lure bugs toward unpowered terminals
                tm = random.choice(open_terms)
                ang, r = random.uniform(0, math.tau), random.uniform(2.0, 5.0)
                x, z = tm[0] + math.cos(ang) * r, tm[1] + math.sin(ang) * r
                lim = self.arena - 2
                x, z = max(-lim, min(lim, x)), max(-lim, min(lim, z))
            else:
                ang, r = random.uniform(0, math.tau), random.uniform(0.3, 0.7) * self.arena
                x, z = math.cos(ang) * r, math.sin(ang) * r
            if math.hypot(x - self.player.x, z - self.player.z) > 8:
                break
        bug = Bug(kind, (x, 0, z), self.arena, self.speed_mult)
        bug.parent = self.root
        bug.hit_swing = -1
        self.bugs.append(bug)
        self.fx.burst(Vec3(x, 0.8, z), BUG_TYPES[kind]["color"], 8, 1.5)

    def _update_bugs(self, dt):
        from ursina import destroy
        px, pz = self.player.x, self.player.z
        for bug in list(self.bugs):
            res = bug.advance(dt, (px, pz), self.sector.obstacles)
            if res == "escaped":
                self.bugs.remove(bug)
                destroy(bug)
                if not self.finishing:
                    self._on_escape(bug)
            elif bug.state == "captured" and bug.capture_t >= 0.35:
                self.bugs.remove(bug)
                destroy(bug)

    def _on_escape(self, bug):
        self.level_incorrect += 1
        self.sound("wrong")
        dead = self.tracker.escape()
        self.say(f"{story.EVA_LINES['life_lost']} A {bug.cfg['label']} reached users: that is how real "
                 f"bugs ship. Lives left: {self.tracker.lives}.", "bad", "E.V.A.")
        if dead:
            self.fail_level("All three lives lost: too many bugs escaped CyberCore.",
                            "Bugs that escape testing reach users. That is why teams test early and often "
                            "instead of hoping to catch everything at the end.")

    def _net_hits(self):
        p = self.player
        for bug in list(self.bugs):
            if bug.state not in ("run", "stunned") or bug.hit_swing == self.swing_id:
                continue
            if self.net.hits((p.x, p.z), p.facing, (bug.x, bug.z), bug.radius, bug.height):
                bug.hit_swing = self.swing_id
                if bug.take_hit():
                    self._on_capture(bug)
                else:
                    self.sound("hit")
                    self.fx.burst(Vec3(bug.x, 1.0, bug.z), "#ffffff", 8, 2.0)
                    self.say(f"{bug.cfg['label']} cracked! It needs {bug.hp} more hit(s). "
                             "Tougher bugs take repeated, careful testing.", "info", "E.V.A.", 3.5)

    def _on_capture(self, bug):
        if bug.scored:                 # never score the same enemy twice
            return
        bug.scored = True
        kind = bug.kind
        term_idx = None
        for i, term in enumerate(self.sector.terminals):
            if math.hypot(bug.x - term[0], bug.z - term[1]) <= TERMINAL_RANGE:
                term_idx = i
                break
        events = self.tracker.capture(kind, term_idx)
        idx = self.lesson_idx.get(kind, 0)
        self.lesson_idx[kind] = idx + 1
        lessons = story.BUG_LESSONS[kind]
        self.award(BUG_TYPES[kind]["points"], True, lessons[idx % len(lessons)], "E.V.A.")
        self.fx.burst(Vec3(bug.x, 1.0, bug.z), BUG_TYPES[kind]["color"], 18, 3.0)
        self.sound("capture")
        if "terminal_restored" in events:
            restore_terminal(self.sector.terminals[term_idx])
            self.say(story.EVA_LINES["terminal"] + " Capturing bugs near it powered it back up.", "good", "E.V.A.")
        if "fragment_drop" in events:
            frag = box(self.root, (bug.x, 1.2, bug.z), 0.55, "#fbbf24", rotation=Vec3(30, 30, 0))
            self.fragments.append(frag)

    # ------------------------------------------------------------ fragments/reactor
    def _update_fragments(self, dt):
        from ursina import destroy
        px, pz = self.player.x, self.player.z
        for frag in list(self.fragments):
            frag.rotation_y += 120 * dt
            frag.y = 1.2 + math.sin(self.time_used * 3 + frag.x) * 0.25
            if math.hypot(frag.x - px, frag.z - pz) < 1.6:
                self.fragments.remove(frag)
                destroy(frag)
                events = self.tracker.collect_fragment()
                self.fx.burst(Vec3(frag.x, 1.2, frag.z), "#fbbf24", 14, 2.5)
                self.sound("unlock")
                self.popup("FRAGMENT", "gold", 0.0, 0.2)
                msg = story.EVA_LINES["fragment"]
                if "null_hint" in events:
                    msg = story.EVA_LINES["null_hint"]
                if "null_reveal" in events:
                    msg = story.EVA_LINES["null_reveal"]
                self.say(msg + " Logs and fragments help reconstruct what really went wrong.", "info", "E.V.A.")

    def _update_reactor(self, dt):
        t = self.tracker
        if not t.reactor_phase or self.finishing:
            return
        rx, rz, rr, pad = self.sector.reactor
        if not self.reactor_announced:
            self.reactor_announced = True
            pad.color = col("#fbbf24", 0.85)
            self.say(story.EVA_LINES["reactor"], "info", "E.V.A.")
        on_pad = math.hypot(self.player.x - rx, self.player.z - rz) < rr
        t.update_reactor(on_pad, dt)

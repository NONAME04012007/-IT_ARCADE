"""GAME 04 - DIGITAL SHIELD: 3D tower defense + firewall configuration decisions."""
import math
import random

from ursina import Entity, Vec3, camera, destroy, mouse

from core.fx import box
from core.game_base import BaseGame
from games.digital_shield import story
from games.digital_shield.defense_system import TOWER_ORDER, TOWERS, DefenseSystem, make_waves, tile_to_world
from games.digital_shield.environment import Arena, threat_model, tower_model
from games.digital_shield.firewall import evaluate, pick
from games.digital_shield.ui import FirewallConsole, Toolbar, WavePanel

BLOCK_POINTS, WAVE_POINTS, NODE_BONUS = 20, 100, 100
HINT_COST = 10


class DigitalShieldGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.defense = None
        self.arena = None
        self.console = None

    def _camera(self):
        camera.position = Vec3(0, 15.5, -9.0)
        camera.rotation = Vec3(60, 0, 0)

    def build_backdrop(self):
        d = DefenseSystem(1, 1)
        self.arena = Arena(self.root, d, lambda t: None)
        self._camera()

    # ------------------------------------------------------------------- level
    def build_level(self, level):
        self.defense = DefenseSystem(level, self.difficulty)
        self.arena = Arena(self.root, self.defense, self.tile_clicked)
        self._camera()
        self.waves = make_waves(level, self.difficulty)
        self.wave_idx = 0
        self.phase = "build"
        self.wave_t = 0.0
        self.spawn_queue = []
        self.threat_models, self.tower_models, self.beams = {}, [], []
        self.selected = "firewall"
        self.hover_tile = None
        self.console = None
        self.toolbar = Toolbar(self.screen, self.select_tower, self.start_wave)
        self.wavepanel = WavePanel(self.screen)
        self._refresh_ui()
        self.say(self.level_info["brief"], "info", "COMMANDER SENTINEL", 9.0)

    def teardown_level(self):
        if self.console is not None:
            self.console.destroy()
        self.console = None
        self.defense = None

    # ----------------------------------------------------------------- actions
    def select_tower(self, kind):
        self.selected = kind
        self.sound("click")
        self._refresh_ui()

    def tile_clicked(self, tile):
        if self.state != "playing" or self.paused or self.phase == "challenge" or self.defense is None:
            return
        ok, msg = self.defense.place(self.selected, tile)
        if ok:
            self.tower_models.append(tower_model(self.root, self.selected, tile))
            x, z = tile_to_world(*tile)
            self.fx.burst(Vec3(x, 0.8, z), TOWERS[self.selected]["color"], 12, 2.0)
            self.sound("unlock")
        else:
            self.say(msg, "bad", "SYSTEM", 3.5)
            self.sound("wrong")
        self._refresh_ui()

    def start_wave(self):
        if self.state != "playing" or self.paused or self.phase != "build":
            return
        self.phase = "wave"
        self.wave_t = 0.0
        self.spawn_queue = list(self.waves[self.wave_idx])
        self.say(f"Wave {self.wave_idx + 1} incoming!", "info", "COMMANDER SENTINEL", 3.0)

    def hint(self):
        if self.state != "playing" or self.paused or self.defense is None:
            return
        d = self.defense
        kinds = {t.kind for t in d.towers}
        if not d.towers:
            text = "Build a Firewall Tower on a dark tile next to a corner of the data path."
        elif "intruder" in [k for w in self.waves for _, k, _ in w] and not kinds & {"filter", "monitor", "scanner"}:
            text = "Unauthorized-access threats are stealthy. A Filter, Monitoring Station or Scanner reveals them."
        elif "shield" not in kinds and len(d.nodes) > 1:
            text = "A Shield Generator near a server node absorbs leaks and protects its bonus."
        else:
            text = "A Monitoring Station boosts nearby towers by 30%. Place towers where the path bends."
        self.use_hint(HINT_COST, text, "COMMANDER SENTINEL")

    # ---------------------------------------------------------------- firewall
    def _open_console(self):
        self.phase = "challenge"
        records = pick(self.level, random.Random(self.level * 7 + self.wave_idx), 3)
        self.console = FirewallConsole(self.screen, records, self._answer, self._console_done)

    def _answer(self, record, ans):
        correct, pts, text = evaluate(record, ans)
        if correct:
            self.award(pts, True)
            self.defense.energy += 30
        else:
            self.penalize(-pts, wrong=True)
        return correct, text

    def _console_done(self):
        self.console.destroy()
        self.console = None
        if self.wave_idx >= len(self.waves) - 1:
            prot = self.defense.protected_nodes
            lesson = self.level_info["edu"]
            if prot:
                lesson += f" {prot} server node(s) stayed fully protected."
            self.complete_level(lesson=lesson, bonus=NODE_BONUS * prot)
            return
        else:
            self.wave_idx += 1
            self.phase = "build"
            self.say("Wave cleared. Reinforce your defenses, then start the next wave.", "info",
                     "COMMANDER SENTINEL", 5.0)
        self._refresh_ui()

    # ----------------------------------------------------------------- display
    def _refresh_ui(self):
        d = self.defense
        if d is None:
            return
        self.toolbar.refresh(self.selected, d.energy)
        self.wavepanel.update(f"WAVE {min(self.wave_idx + 1, len(self.waves))}/{len(self.waves)}   "
                              f"{'ACTIVE' if self.phase == 'wave' else self.phase.upper()}",
                              d.energy, d.integrity, d.max_integrity,
                              f"Nodes intact: {d.protected_nodes}/{len(d.nodes)}   Blocked: {d.blocked_count}")
        self.set_status(f"Integrity {int(max(0, d.integrity))}", "danger" if d.integrity < d.max_integrity * 0.35 else "muted")

    def _beam(self, a, b):
        dx, dz = b[0] - a[0], b[1] - a[1]
        dist = math.hypot(dx, dz)
        e = box(self.root, ((a[0] + b[0]) / 2, 1.0, (a[1] + b[1]) / 2), (0.07, 0.07, max(0.1, dist)), "#ffffff", 0.9)
        e.rotation_y = math.degrees(math.atan2(dx, dz))
        self.beams.append([e, 0.12])

    def _model_for(self, th):
        m = self.threat_models.get(th)
        if m is None:
            m = threat_model(self.root, th.kind, th.cfg)
            self.threat_models[th] = m
        return m

    # -------------------------------------------------------------------- loop
    def tick(self, dt):
        d = self.defense
        if d is None:
            return
        self.arena.update(dt, self.time_used, d)
        for m in self.tower_models:
            if getattr(m, "spin", None) is not None:
                m.spin.rotation_y += 120 * dt
        # hover highlight
        he = mouse.hovered_entity
        tile = next((t for t, e in self.arena.tiles.items() if e is he), None)
        if tile != self.hover_tile:
            if self.hover_tile is not None:
                self.arena.highlight(self.hover_tile, False)
            if tile is not None:
                self.arena.highlight(tile, True, d.can_place(tile))
            self.hover_tile = tile
        for b in list(self.beams):
            b[1] -= dt
            if b[1] <= 0:
                destroy(b[0])
                self.beams.remove(b)
        if self.phase == "challenge":
            return
        events = d.update(dt)
        if self.phase == "wave":
            self.wave_t += dt
            while self.spawn_queue and self.spawn_queue[0][0] <= self.wave_t:
                _, kind, pi = self.spawn_queue.pop(0)
                d.spawn(kind, pi)
        for ev in events:
            kind = ev[0]
            if kind == "shot":
                self._beam(ev[1].pos, ev[2].pos)
            elif kind == "kill":
                th = ev[1]
                px, pz = th.pos
                self.fx.burst(Vec3(px, 0.8, pz), th.cfg["color"], 10, 2.5)
                self.level_score += BLOCK_POINTS
                self.sound("correct")
            elif kind == "pulse":
                self.fx.burst(Vec3(ev[1].pos[0], 1.0, ev[1].pos[1]), "#fbbf24", 18, 4.0)
            elif kind == "leak":
                th, node, through, absorbed = ev[1:]
                self.fx.burst(Vec3(node.pos[0], 1.0, node.pos[1]), "#ff4d5e" if through else "#3b82f6", 16, 3.0)
                if through:
                    self.penalize(0, f"A {th.cfg['name']} reached a server node! Integrity -{int(through)}.", "ALERT")
                else:
                    self.say("The shield absorbed the breach.", "good", "SHIELD", 3.0)
        # sync visuals
        for th in d.threats:
            m = self._model_for(th)
            x, z = th.pos
            m.position = Vec3(x, 0.15 + 0.1 * math.sin(self.time_used * 6 + th.dist), z)
            m.rotation_y += 90 * dt
            m.body.alpha = 1.0 if th.visible else 0.12
            m.hp_bar.scale_x = max(0.02, th.cfg["size"] * 1.2 * th.hp / th.max_hp)
        for th in list(self.threat_models):
            if not th.alive:
                destroy(self.threat_models.pop(th))
        self._refresh_ui()
        if d.failed:
            self.fail_level("Network integrity reached zero.",
                            "Layer your defenses: reveal stealth threats, slow fast ones, and shield your servers.")
            return
        if self.phase == "wave" and not self.spawn_queue and not d.threats:
            self.award(WAVE_POINTS, False, f"Wave {self.wave_idx + 1} cleared!", "COMMANDER SENTINEL")
            self.fx.burst(Vec3(0, 2, 0), "#34d399", 30, 5.0)
            self._open_console()

    def handle_key(self, key):
        if key == "space":
            self.start_wave()
        elif key == "h":
            self.hint()
        elif key in "12345" and len(key) == 1:
            self.select_tower(TOWER_ORDER[int(key) - 1])

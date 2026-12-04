"""GAME 03 - HARDWARE HERO: 3D identification, matching and interactive assembly."""
import random

from ursina import Entity, Text, Vec3, camera

from core.game_base import BaseGame
from core.ui_manager import button, col, label, panel, wrap
from games.hardware_hero import story
from games.hardware_hero.assembly_system import FLAWLESS_BONUS, INCORRECT_PENALTY, INSTALL_POINTS, Assembly
from games.hardware_hero.components import MATCH_SETS, PARTS, PREINSTALLED, identify_prompts
from games.hardware_hero.environment import CASE_Z, SHELF, SLOT_XY, Lab, build_part
from games.hardware_hero.player import Spark, Tech01

MODES = {1: "identify", 2: "assemble", 3: "match", 4: "match", 5: "assemble"}
IDENTIFY_POINTS, MATCH_POINTS, HINT_COST = 50, 50, 10
FINISH_DELAY = 1.6
TRAY_MAX_W, TRAY_SCALE = 7.4, 0.8


def label3d(parent, text, pos, scale=14, color_name="text"):
    return Text(text=text, parent=parent, position=Vec3(*pos), scale=scale, origin=(0, 0),
                billboard=True, color=col(color_name))


class HardwareHeroGame(BaseGame):
    INFO = story.INFO

    def initialize(self):
        self.parts3d = {}
        self.base_scale = {}
        self.anims = []
        self.lab = None

    # ------------------------------------------------------------------ scenery
    def build_backdrop(self):
        self.lab = Lab(self.root)
        Tech01(self.root)
        Spark(self.root)
        camera.position = Vec3(0, 3.6, -3.5)
        camera.rotation = Vec3(6, 0, 0)

    def build_level(self, level):
        self.mode = MODES[level]
        self.lab = Lab(self.root, with_case=self.mode == "assemble")
        Tech01(self.root)
        Spark(self.root)
        camera.position = Vec3(0, 3.6, -3.5)
        camera.rotation = Vec3(6, 0, 0)
        self.parts3d, self.base_scale, self.anims = {}, {}, []
        self.selected = None
        self.finishing, self.finish_t = False, 0.0
        self.ui_l = Entity(parent=self.screen)
        self.tip = label(self.ui_l, "", 0.0, 0.33, 0.95, "gold")
        getattr(self, "_setup_" + self.mode)()
        self.say(self.level_info["brief"], "info", "PROFESSOR CIRCUIT", 8.0)

    def teardown_level(self):
        self.parts3d, self.anims = {}, []

    # ------------------------------------------------------------------- helpers
    def _add_part(self, pid, kind, pos, scale, show_tip=True, tip_text=None):
        root, hit = build_part(self.root, kind, pos, scale)
        self.parts3d[pid] = (root, hit)
        self.base_scale[pid] = scale
        hit.on_click = lambda p=pid: self.part_clicked(p)
        hit.on_mouse_enter = lambda p=pid: self._hover(p, True, show_tip, tip_text)
        hit.on_mouse_exit = lambda p=pid: self._hover(p, False, show_tip, tip_text)
        return root

    def _apply_scale(self, pid, hovered=False):
        root = self.parts3d[pid][0]
        k = 1.0 + (0.25 if pid == self.selected else 0.0) + (0.1 if hovered else 0.0)
        root.scale = self.base_scale[pid] * k

    def _hover(self, pid, on, show_tip, tip_text):
        if pid in self.parts3d and not self.finishing:
            self._apply_scale(pid, on)
        if show_tip:
            self.tip.text = (tip_text or PARTS[pid]["name"]) if on else ""

    def _glow(self, pid, color_name):
        root = self.parts3d[pid][0]
        self.fx.burst(Vec3(root.x, root.y, root.z - 0.3), color_name, 14, 2.5)

    def _finish_soon(self):
        self.finishing = True
        self.finish_t = 0.0

    # ======================================================== ACTIVITY A: identify
    def _setup_identify(self):
        for key, (x, y) in SHELF.items():
            self._add_part(key, key, (x + 0.6, y, 8.4), 1.0, show_tip=False)
        self.queue = identify_prompts()
        random.shuffle(self.queue)
        self.total = len(self.queue)
        self.wrong = 0
        panel(self.ui_l, 0.0, 0.33, 1.25, 0.07, fill="bg2", border="cyan", alpha=0.9)
        self.prompt = label(self.ui_l, "", -0.58, 0.33, 0.9, "text", origin=(-0.5, 0))
        button(self.ui_l, "HINT (H)  -10", 0.52, 0.33, 0.2, 0.045, on_click=self.hint, text_scale=0.7, border_color="gold")
        self.tip.enabled = False
        self._next_prompt()

    def _next_prompt(self):
        if not self.queue:
            self.prompt.text = "All components identified!"
            self._finish_soon()
            return
        self.prompt.text = self.queue[0][1]
        self.set_status(f"Identified {self.total - len(self.queue)}/{self.total}", "muted")

    def _identify_click(self, key):
        target = self.queue[0][0]
        if key == target:
            self.award(IDENTIFY_POINTS, True, f"Correct! {PARTS[key]['name']}: {PARTS[key]['function']}", "PROFESSOR CIRCUIT")
            self._glow(key, "#34d399")
            self.queue.pop(0)
            self.wrong = 0
            self._next_prompt()
            return
        self.wrong += 1
        self.fx.burst(Vec3(*self.parts3d[key][0].position), "#ff4d5e", 8, 2)
        if self.wrong >= 2:
            self.penalize(0, f"Not that one. The answer was the {PARTS[target]['name']}: {PARTS[target]['function']}",
                          "PROFESSOR CIRCUIT")
            self._glow(target, "#fbbf24")
            self.queue.pop(0)
            self.wrong = 0
            self._next_prompt()
        else:
            self.penalize(0, f"That is the {PARTS[key]['name']}: {PARTS[key]['function']} Try again.",
                          "PROFESSOR CIRCUIT")

    def hint(self):
        if self.state != "playing" or self.paused or self.finishing:
            return
        if self.mode == "identify" and self.queue:
            target = self.queue[0][0]
            other = random.choice([k for k in PARTS if k != target])
            a, b = sorted([PARTS[target]["short"], PARTS[other]["short"]])
            self.use_hint(HINT_COST, f"It is either the {a} or the {b}.", "SPARK")
        elif self.mode == "match":
            left = [k for k, _ in self.pairs if k not in self.matched]
            if left:
                k = left[0]
                self.use_hint(HINT_COST, f"Try the {PARTS[k]['name']}: " + " ".join(PARTS[k]["function"].split()[:4]) + "...", "SPARK")
        elif self.mode == "assemble":
            self.use_hint(HINT_COST, self.asm.hint(), "SPARK")

    # ========================================================= ACTIVITY B: match
    def _setup_match(self):
        self.pairs = list(MATCH_SETS[self.level])
        self.matched = set()
        n = len(self.pairs)
        for i, (key, _) in enumerate(self.pairs):
            x = -6.2 + i * 2.5
            self._add_part(key, key, (x, 2.6, 7.4), 1.1)
            Entity(parent=self.root, model="cube", position=Vec3(x, 0.9, 7.4), scale=(1.8, 1.4, 1.8),
                   color=col("#16303a"))
            label3d(self.root, PARTS[key]["short"], (x, 1.0, 6.3))
        panel(self.ui_l, 0.0, 0.33, 1.25, 0.07, fill="bg2", border="cyan", alpha=0.9)
        self.prompt = label(self.ui_l, "Click a component, then click the card that describes it.", -0.58, 0.33,
                            0.9, "text", origin=(-0.5, 0))
        button(self.ui_l, "HINT (H)  -10", 0.52, 0.33, 0.2, 0.045, on_click=self.hint, text_scale=0.7, border_color="gold")
        order = list(self.pairs)
        random.shuffle(order)
        self.cards = {}
        y = 0.22
        for key, text in order:
            shown = wrap(text, 0.50, 0.75)
            h = 0.06 + 0.028 * shown.count("\n")
            b, lab = button(self.ui_l, shown, 0.60, y - h / 2, 0.55, h, on_click=lambda k=key: self._card_click(k),
                            text_scale=0.75, border_color="blue")
            self.cards[key] = lab
            y -= h + 0.03
        self.set_status(f"Matched 0/{n}", "muted")

    def _match_click(self, key):
        if key in self.matched:
            return
        old = self.selected
        self.selected = key
        if old in self.parts3d:
            self._apply_scale(old)
        self._apply_scale(key, True)
        self.tip.text = f"SELECTED: {PARTS[key]['name']}"
        self.sound("click")

    def _card_click(self, card_key):
        if self.state != "playing" or self.paused or card_key in self.matched:
            return
        if self.selected is None:
            self.say("Select a component first, then choose its description.", "info", "SPARK", 3.0)
            return
        if self.selected == card_key:
            self.matched.add(card_key)
            self.award(MATCH_POINTS, True, f"Correct! {PARTS[card_key]['name']}: {PARTS[card_key]['function']}",
                       "PROFESSOR CIRCUIT")
            self.cards[card_key].color = col("good")
            self._glow(card_key, "#34d399")
            self.selected = None
            self._apply_scale(card_key)
            self.tip.text = ""
            self.set_status(f"Matched {len(self.matched)}/{len(self.pairs)}", "muted")
            if len(self.matched) == len(self.pairs):
                self._finish_soon()
        else:
            self.penalize(0, f"Not quite: the {PARTS[self.selected]['name']} is described as: "
                             f"{PARTS[self.selected]['function']}", "PROFESSOR CIRCUIT")

    # ====================================================== ACTIVITY C: assemble
    def _setup_assemble(self):
        self.asm = Assembly(self.level)
        self.ghosts = {}
        # tray layout in rows
        rows, cur, w = [], [], 0.0
        for p in self.asm.parts.values():
            pw = max(PARTS[p["kind"]]["size"][0], 0.5) * TRAY_SCALE
            if cur and w + pw > TRAY_MAX_W:
                rows.append(cur)
                cur, w = [], 0.0
            cur.append((p, pw))
            w += pw + 0.45
        rows.append(cur)
        for ri, row in enumerate(rows):
            x = -7.7
            for p, pw in row:
                self._add_part(p["id"], p["kind"], (x + pw / 2, 3.5 - ri * 1.9, 5.8), TRAY_SCALE,
                               tip_text=f"{PARTS[p['kind']]['name']}  [{p['spec']}]")
                label3d(self.root, f"{p['label']}\n{p['spec']}", (x + pw / 2, 3.5 - ri * 1.9 - 0.95, 5.6), 10)
                x += pw + 0.45
        if "motherboard" in PREINSTALLED[self.level]:
            bx, by = SLOT_XY["motherboard"]
            build_part(self.root, "motherboard", (bx, by, CASE_Z), 1.0)
        for slot in self.asm.required:
            size = PARTS[slot]["size"]
            x, y = SLOT_XY[slot]
            g = Entity(parent=self.root, model="cube", position=Vec3(x, y, CASE_Z - 0.2),
                       scale=(size[0], size[1], 0.12), color=col("#22d3ee", 0.0), collider="box")
            g.on_click = lambda s=slot: self.slot_clicked(s)
            g.on_mouse_enter = lambda s=slot: self._slot_tip(s, True)
            g.on_mouse_exit = lambda s=slot: self._slot_tip(s, False)
            self.ghosts[slot] = g
        panel(self.ui_l, 0.0, 0.33, 1.25, 0.07, fill="bg2", border="cyan", alpha=0.9)
        self.prompt = label(self.ui_l, "", -0.58, 0.33, 0.9, "text", origin=(-0.5, 0))
        button(self.ui_l, "HINT (H)  -10", 0.52, 0.33, 0.2, 0.045, on_click=self.hint, text_scale=0.7, border_color="gold")
        self._refresh_ghosts()
        self._assembly_status()

    def _assembly_status(self):
        a = self.asm
        done = len(a.required) - len(a.remaining)
        self.set_status(f"Installed {done}/{len(a.required)}   Mistakes {a.mistakes}", "danger" if a.mistakes else "muted")
        sel = self.asm.parts[self.selected] if self.selected in self.asm.parts else None
        self.prompt.text = (f"HOLDING: {PARTS[sel['kind']]['name']} [{sel['spec']}]  - click its slot (Q/E rotate)"
                            if sel else "Click a part from the tray to pick it up.")

    def _slot_tip(self, slot, on):
        if self.difficulty < 2:
            self.tip.text = PARTS[slot]["name"] + " slot" if on else ""

    def _refresh_ghosts(self):
        sel_kind = self.asm.parts[self.selected]["kind"] if self.selected in self.asm.parts else None
        for slot, g in self.ghosts.items():
            if slot in self.asm.filled:
                g.color = col("#34d399", 0.0)
                g.collider = None
                continue
            alpha = 0.0
            if self.difficulty == 0:
                alpha = 0.55 if slot == sel_kind else 0.25
            elif self.difficulty == 1 and slot == sel_kind:
                alpha = 0.5
            g.color = col("#34d399" if slot == sel_kind else "#22d3ee", alpha)

    def slot_clicked(self, slot):
        if self.state != "playing" or self.paused or self.finishing or self.selected not in self.asm.parts:
            if self.selected is None and self.mode == "assemble":
                self.say("Pick up a part from the tray first.", "info", "SPARK", 3.0)
            return
        pid = self.selected
        res = self.asm.install(pid, slot)
        if res["ok"]:
            self.award(INSTALL_POINTS, True, res["message"], "PROFESSOR CIRCUIT")
            root = self.parts3d[pid][0]
            size = PARTS[slot]["size"]
            x, y = SLOT_XY[slot]
            self.anims.append([root, Vec3(x, y, CASE_Z - (0.0 if slot == "motherboard" else 0.15)), 1.0])
            self.parts3d[pid][1].enabled = False
            self.fx.burst(Vec3(x, y, CASE_Z - 0.4), "#34d399", 16, 3)
            self.selected = None
            self._refresh_ghosts()
            if self.asm.complete:
                self._on_assembled()
        else:
            if res["points"] < 0:
                self.penalize(-res["points"], res["message"], "SPARK")
            else:
                self.say(res["message"], "info", "SPARK", 4.0)
            self.fx.burst(Vec3(*self.ghosts[slot].position), "#ff4d5e", 8, 2)
        self._assembly_status()

    def _on_assembled(self):
        self.lab.glow_complete()
        for i in range(4):
            self.fx.burst(Vec3(-2 + i * 2.5, 6, 5), random.choice(["#fbbf24", "#34d399", "#22d3ee"]), 22, 4)
        self.say("The workstation boots. Every system in TECH CITY comes back online!", "good", "PROFESSOR CIRCUIT", 4.0)
        self._finish_soon()

    # ====================================================================== input
    def part_clicked(self, pid):
        if self.state != "playing" or self.paused or self.finishing:
            return
        if self.mode == "identify":
            self._identify_click(pid)
        elif self.mode == "match":
            self._match_click(pid)
        else:
            if pid in self.asm.installed_parts:
                return
            old = self.selected
            self.selected = pid
            if old in self.parts3d:
                self._apply_scale(old)
            self._apply_scale(pid, True)
            self._refresh_ghosts()
            self._assembly_status()
            self.sound("click")

    def handle_key(self, key):
        if key == "h":
            self.hint()
        elif key in ("q", "e") and self.mode == "assemble" and self.selected in self.parts3d:
            self.parts3d[self.selected][0].rotation_z += 90 if key == "e" else -90

    # ======================================================================= loop
    def tick(self, dt):
        self.lab.update(dt)
        for a in list(self.anims):
            root, target, k = a
            root.position = root.position + (target - root.position) * min(1.0, dt * 6)
            root.scale = root.scale + (Vec3(1, 1, 1) - root.scale) * min(1.0, dt * 6)
            root.rotation_z *= max(0.0, 1 - dt * 8)
        if self.finishing:
            self.finish_t += dt
            if self.finish_t >= FINISH_DELAY:
                bonus = FLAWLESS_BONUS if (self.mode == "assemble" and self.asm.flawless) else 0
                lesson = ""
                if self.mode == "assemble" and bonus:
                    lesson = self.level_info["edu"] + " Flawless assembly bonus earned!"
                self.complete_level(lesson=lesson, bonus=bonus)

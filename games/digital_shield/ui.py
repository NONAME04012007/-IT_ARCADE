"""Digital Shield UI: defense toolbar, wave panel and the firewall configuration console."""
from ursina import Entity, Vec3

from core.ui_manager import button, clear, col, label, panel, wrap
from games.digital_shield.defense_system import TOWER_ORDER, TOWERS
from games.digital_shield.firewall import ANSWERS, POLICY


class Toolbar:
    def __init__(self, parent, on_select, on_start):
        self.labels = {}
        panel(parent, -0.745, 0.075, 0.27, 0.62, fill="bg", border="cyan", alpha=0.7, bw=0.002)
        label(parent, "DEFENSES", -0.745, 0.35, 0.8, "cyan")
        y = 0.295
        for i, kind in enumerate(TOWER_ORDER):
            cfg = TOWERS[kind]
            b, lab = button(parent, f"{i + 1}  {cfg['name']}\nenergy {cfg['cost']}", -0.745, y, 0.25, 0.085,
                            on_click=lambda k=kind: on_select(k), text_scale=0.65, border_color=cfg["color"])
            self.labels[kind] = lab
            y -= 0.1
        self.info = label(parent, "", -0.745, -0.215, 0.55, "muted")
        button(parent, "START WAVE (SPACE)", 0.70, -0.29, 0.30, 0.05, on_click=on_start, text_scale=0.7,
               border_color="good")

    def refresh(self, selected, energy):
        for kind, lab in self.labels.items():
            lab.color = col("gold" if kind == selected else ("text" if energy >= TOWERS[kind]["cost"] else "muted"))
        if selected:
            self.info.text = wrap(TOWERS[selected]["desc"], 0.25, 0.55)


class WavePanel:
    def __init__(self, parent):
        panel(parent, 0.70, 0.2, 0.33, 0.3, fill="bg", border="cyan", alpha=0.7, bw=0.002)
        self.wave = label(parent, "", 0.54, 0.31, 0.85, "text", origin=(-0.5, 0))
        self.energy = label(parent, "", 0.54, 0.265, 0.85, "gold", origin=(-0.5, 0))
        self.integ = label(parent, "", 0.54, 0.22, 0.85, "text", origin=(-0.5, 0))
        from core.ui_manager import bar
        self._bar = bar(parent, 0.70, 0.19, 0.28, 0.016, 1.0, fill="good")
        self.nodes = label(parent, "", 0.54, 0.145, 0.7, "muted", origin=(-0.5, 0))

    def update(self, wave_text, energy, integrity, max_integrity, nodes_text):
        self.wave.text = wave_text
        self.energy.text = f"ENERGY  {int(energy)}"
        self.integ.text = f"INTEGRITY  {int(max(0, integrity))}/{int(max_integrity)}"
        self._bar(max(0, integrity) / max_integrity)
        self.nodes.text = nodes_text


class FirewallConsole:
    """Between-wave decisions on fictional traffic records."""

    def __init__(self, parent, records, on_answer, on_finish):
        self.root = Entity(parent=parent, position=Vec3(0, 0.02, 0))
        self.records, self.on_answer, self.on_finish = records, on_answer, on_finish
        self.i = 0
        self.show()

    def show(self):
        r = self.root
        clear(r)
        rec = self.records[self.i]
        panel(r, 0, 0.0, 1.5, 0.74, fill="bg2", border="cyan", alpha=0.97)
        label(r, f"FIREWALL CONFIGURATION  -  record {self.i + 1} of {len(self.records)}", -0.72, 0.32, 1.1,
              "cyan", origin=(-0.5, 0))
        label(r, "\n".join(wrap(p, 1.42, 0.62) for p in POLICY), -0.72, 0.27, 0.62, "muted", origin=(-0.5, 0.5))
        panel(r, 0, -0.03, 1.4, 0.2, fill="panel", border="blue", alpha=0.95)
        label(r, f"SOURCE  {rec['src']}          DESTINATION  {rec['dst']}", -0.66, 0.025, 0.85, "text", origin=(-0.5, 0))
        label(r, f"PORT  {rec['port']}   PROTOCOL  {rec['proto']}", -0.66, -0.025, 0.85, "text", origin=(-0.5, 0))
        label(r, "NOTE  " + rec["note"], -0.66, -0.075, 0.85, "gold", origin=(-0.5, 0))
        self.actions = Entity(parent=r)
        for k, ans in enumerate(ANSWERS):
            colr = ("good", "danger", "gold")[k]
            button(self.actions, ans.upper() if ans != "Flagged" else "FLAG FOR REVIEW", -0.45 + k * 0.45, -0.2, 0.40, 0.065,
                   on_click=lambda a=ans: self.answer(a), border_color=colr, text_scale=0.9)
        self.feedback = label(r, "", -0.66, -0.26, 0.8, "text", origin=(-0.5, 0.5))

    def answer(self, ans):
        clear(self.actions)
        correct, text = self.on_answer(self.records[self.i], ans)
        self.feedback.text = wrap(("CORRECT. " if correct else "INCORRECT. ") + text, 1.3, 0.8)
        self.feedback.color = col("good" if correct else "danger")
        last = self.i == len(self.records) - 1
        button(self.actions, "CONTINUE" if last else "NEXT RECORD", 0.55, -0.3, 0.3, 0.055, on_click=self.advance,
               border_color="good")

    def advance(self):
        if self.i == len(self.records) - 1:
            self.on_finish()
        else:
            self.i += 1
            self.show()

    def destroy(self):
        from ursina import destroy
        destroy(self.root)

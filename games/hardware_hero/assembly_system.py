"""Assembly rules: slot matching, compatibility, ordering and scoring. Pure Python."""
from games.hardware_hero.components import (BOARD_SPEC, PARTS, PREINSTALLED, REQUIRED_SLOTS, TRAYS)

INSTALL_POINTS, INCORRECT_PENALTY, FLAWLESS_BONUS = 100, 20, 150


class Assembly:
    def __init__(self, level):
        self.level = level
        self.parts = {p["id"]: p for p in TRAYS[level]}
        self.required = list(REQUIRED_SLOTS[level])
        self.filled = {k: "(pre-installed)" for k in PREINSTALLED[level]}   # slot -> part id
        self.mistakes = 0
        self.installed_parts = set()

    def install(self, part_id, slot):
        """Try to install a part. Returns dict(ok, code, points, message)."""
        part = self.parts[part_id]
        name = PARTS[part["kind"]]["name"]
        if part_id in self.installed_parts:
            return self._res(False, "already", 0, f"The {name} is already installed.", count=False)
        if slot in self.filled:
            return self._res(False, "occupied", 0, f"The {PARTS[slot]['short']} slot is already filled.", count=False)
        if part["kind"] != slot:
            return self._res(False, "wrong_slot", -INCORRECT_PENALTY,
                             f"The {name} does not go in the {PARTS[slot]['short']} slot. "
                             f"Remember: {PARTS[part['kind']]['function']}")
        if slot != "motherboard" and "motherboard" not in self.filled:
            return self._res(False, "needs_board", -INCORRECT_PENALTY,
                             "Install the motherboard first: every other component connects to it.")
        if not part["ok"]:
            return self._res(False, "incompatible", -INCORRECT_PENALTY,
                             f"Incompatible ({part['spec']}): {part['reason']}")
        self.filled[slot] = part_id
        self.installed_parts.add(part_id)
        return self._res(True, "ok", INSTALL_POINTS,
                         f"{name} installed. {PARTS[part['kind']]['function']}")

    def _res(self, ok, code, points, message, count=True):
        if not ok and count:
            self.mistakes += 1
        return dict(ok=ok, code=code, points=points, message=message)

    @property
    def complete(self):
        return all(s in self.filled for s in self.required)

    @property
    def remaining(self):
        return [s for s in self.required if s not in self.filled]

    @property
    def flawless(self):
        return self.complete and self.mistakes == 0

    def hint(self):
        """Describe the next sensible step without placing the part."""
        if "motherboard" not in self.filled:
            return "Start with the motherboard: it connects everything else."
        nxt = self.remaining[0]
        bits = {"cpu": f"the CPU with an {BOARD_SPEC['socket']} socket",
                "ram": f"the RAM that is {BOARD_SPEC['memory']}",
                "gpu": "the graphics card (PCIe slot)", "ssd": "the SSD (M.2 slot)",
                "psu": "the power supply (bottom of the case)", "fan": "the cooling fan (top of the case)"}
        return f"Next, install {bits.get(nxt, PARTS[nxt]['name'])}."

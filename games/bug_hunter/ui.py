"""Bug Hunter HUD extras: lives, objectives, net cooldown, controls hint."""
from core.ui_manager import HeartIcon, bar, col, label, panel


class BugHud:
    def __init__(self, container):
        self.container = container
        panel(container, 0.69, 0.14, 0.40, 0.46, fill="bg", border="cyan", alpha=0.65, bw=0.002)
        label(container, "OBJECTIVES", 0.51, 0.34, 0.85, "cyan", origin=(-0.5, 0))
        self.objectives = label(container, "", 0.51, 0.31, 0.8, "text", origin=(-0.5, 0.5))
        label(container, "LIVES", 0.51, 0.04, 0.85, "muted", origin=(-0.5, 0))
        self.hearts = [HeartIcon(container, 0.63 + i * 0.07, 0.04, size=0.045) for i in range(3)]
        label(container, "NET", 0.51, -0.01, 0.7, "muted", origin=(-0.5, 0))
        self._set_net = bar(container, 0.69, -0.01, 0.2, 0.014, 1.0, fill="cyan")
        self._last = None

    def update(self, tracker, net):
        key = (tuple(tracker.objective_lines()), tracker.lives)
        if key != self._last:
            self.objectives.text = "\n".join(tracker.objective_lines())
            for i, heart in enumerate(self.hearts):
                heart.set_alive(i < tracker.lives)
            self._last = key
        ready = 1.0 if net.cooldown <= 0 else 1.0 - net.cooldown / 0.55
        self._set_net(ready)

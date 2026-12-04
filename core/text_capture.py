"""Keyboard text entry via Panda3D's 'keystroke' event (real characters, any layout).

Ursina's input() only reports key *names*; for typing names or code we need the
actual typed character, including symbols such as ; { } ( ) " + < >.
"""


class TextCapture:
    def __init__(self):
        self.callback = None
        self._base = None
        self.active = False   # True only while the real keystroke event is wired up

    def start(self, callback):
        """callback(char) is called with each printable character typed."""
        self.stop()           # never leave a previous listener behind
        self.callback = callback
        try:
            from ursina import application
            self._base = application.base
            self._base.buttonThrowers[0].node().setKeystrokeEvent("keystroke")
            self._base.accept("keystroke", self._on_keystroke)
            self.active = True
        except Exception as exc:
            self.active = False
            print(f"[text] keystroke capture unavailable: {exc}")

    def stop(self):
        self.callback = None
        self.active = False
        try:
            if self._base is not None:
                self._base.ignore("keystroke")
        except Exception:
            pass
        self._base = None

    def _on_keystroke(self, key):
        ch = chr(key) if isinstance(key, int) else str(key)
        if len(ch) == 1 and ch >= " " and ch != "\x7f" and self.callback:
            self.callback(ch)

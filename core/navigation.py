"""Deferred screen navigation.

Button callbacks must never destroy the screen that is currently dispatching the
click. Requests are queued here and applied by the ArcadeManager at the start of
the next frame, which keeps transitions safe and predictable.
"""


class Navigator:
    MENU = "__menu__"
    QUIT = "__quit__"

    def __init__(self):
        self._pending = None

    def request_menu(self):
        self._pending = self.MENU

    def request_game(self, game_id):
        self._pending = game_id

    def request_quit(self):
        self._pending = self.QUIT

    def pop(self):
        target, self._pending = self._pending, None
        return target

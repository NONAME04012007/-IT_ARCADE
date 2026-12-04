"""Small code editor: pure text buffer + Java tokenizer (testable) and an Ursina view."""
import re
from math import floor

KEYWORDS = {"public", "private", "static", "void", "class", "int", "double", "boolean", "String", "return", "if",
            "else", "for", "while", "new", "true", "false", "null", "final", "char", "long"}
TOKEN_RE = re.compile(r'(?P<comment>//[^\n]*)|(?P<string>"(?:\\.|[^"\\])*"?)|(?P<number>\b\d+(?:\.\d+)?\b)|'
                      r'(?P<word>[A-Za-z_]\w*)|(?P<other>\s+|.)')
COLORS = {"comment": "muted", "string": "good", "number": "gold", "keyword": "purple", "word": "text",
          "other": "text"}
INDENT = "    "
MAX_LINES = 40
MAX_LINE_LEN = 90


def tokenize(line):
    """[(text, kind)] covering the whole line. kind in comment/string/number/keyword/word/other."""
    out = []
    for m in TOKEN_RE.finditer(line):
        kind = m.lastgroup
        if kind == "word" and m.group() in KEYWORDS:
            kind = "keyword"
        out.append((m.group(), kind))
    return out


class EditorBuffer:
    def __init__(self, text=""):
        self.set_text(text)

    def set_text(self, text):
        self.lines = text.rstrip("\n").split("\n") or [""]
        self.row = self.col = 0

    @property
    def text(self):
        return "\n".join(self.lines) + "\n"

    def insert(self, ch):
        line = self.lines[self.row]
        if len(line) >= MAX_LINE_LEN:
            return
        self.lines[self.row] = line[:self.col] + ch + line[self.col:]
        self.col += len(ch)

    def newline(self):
        if len(self.lines) >= MAX_LINES:
            return
        line = self.lines[self.row]
        indent = re.match(r"\s*", line).group()
        head, tail = line[:self.col], line[self.col:]
        if head.rstrip().endswith("{"):
            indent += INDENT
        self.lines[self.row] = head
        self.lines.insert(self.row + 1, indent + tail)
        self.row += 1
        self.col = len(indent)

    def backspace(self):
        if self.col > 0:
            line = self.lines[self.row]
            self.lines[self.row] = line[:self.col - 1] + line[self.col:]
            self.col -= 1
        elif self.row > 0:
            prev = self.lines[self.row - 1]
            self.col = len(prev)
            self.lines[self.row - 1] = prev + self.lines[self.row]
            del self.lines[self.row]
            self.row -= 1

    def delete(self):
        line = self.lines[self.row]
        if self.col < len(line):
            self.lines[self.row] = line[:self.col] + line[self.col + 1:]
        elif self.row < len(self.lines) - 1:
            self.lines[self.row] = line + self.lines[self.row + 1]
            del self.lines[self.row + 1]

    def move(self, dr=0, dc=0):
        if dc:
            self.col += dc
            if self.col < 0:
                if self.row > 0:
                    self.row -= 1
                    self.col = len(self.lines[self.row])
                else:
                    self.col = 0
            elif self.col > len(self.lines[self.row]):
                if self.row < len(self.lines) - 1:
                    self.row += 1
                    self.col = 0
                else:
                    self.col = len(self.lines[self.row])
        if dr:
            self.row = max(0, min(len(self.lines) - 1, self.row + dr))
            self.col = min(self.col, len(self.lines[self.row]))

    def home(self):
        self.col = 0

    def end(self):
        self.col = len(self.lines[self.row])

    def key(self, key):
        """Handle a named key. Returns True if consumed."""
        table = {"backspace": self.backspace, "delete": self.delete, "enter": self.newline,
                 "tab": lambda: self.insert(INDENT), "home": self.home, "end": self.end,
                 "left arrow": lambda: self.move(dc=-1), "right arrow": lambda: self.move(dc=1),
                 "up arrow": lambda: self.move(dr=-1), "down arrow": lambda: self.move(dr=1)}
        fn = table.get(key)
        if fn:
            fn()
            return True
        return False


class CodeView:
    """Draws a buffer as coloured per-token Text entities on a UI parent (monospace font)."""
    LINE_H = 0.0245

    def __init__(self, parent, x, y, scale=0.62, font=None, show_cursor=True):
        from ursina import Entity, Text
        self.parent = Entity(parent=parent)
        self.x, self.y, self.scale, self.font = x, y, scale, font
        self.char_width = Text.get_width("M", font=font) * scale
        self.show_cursor = show_cursor
        self.cursor = None
        self.dirty_signature = None

    def place_cursor(self, buf, x, y):
        """Move the buffer cursor to the nearest character position."""
        lh = self.LINE_H * self.scale / 0.62
        row = floor((self.y - y) / lh + 0.5)
        buf.row = max(0, min(len(buf.lines) - 1, row))
        col = floor((x - self.x) / self.char_width + 0.5)
        buf.col = max(0, min(len(buf.lines[buf.row]), col))

    def render(self, buf, error_line=None):
        from ursina import Entity, Text, Vec3, destroy
        from core.ui_manager import col
        sig = (tuple(buf.lines), buf.row, buf.col, error_line)
        if sig == self.dirty_signature:
            return
        self.dirty_signature = sig
        for c in list(self.parent.children):
            destroy(c)
        cw, lh = self.char_width, self.LINE_H * self.scale / 0.62
        for r, line in enumerate(buf.lines):
            y = self.y - r * lh
            Text(text=f"{r + 1:>2}", parent=self.parent, position=Vec3(self.x - 3 * cw, y, -0.02), origin=(-0.5, 0),
                 scale=self.scale, color=col("danger" if error_line == r + 1 else "muted"), font=self.font)
            c = 0
            for text, kind in tokenize(line):
                if text.strip():
                    Text(text=text, parent=self.parent, position=Vec3(self.x + c * cw, y, -0.02), origin=(-0.5, 0),
                         scale=self.scale, color=col(COLORS[kind]), font=self.font)
                c += len(text)
        if self.show_cursor:
            Entity(parent=self.parent, model="quad", color=col("cyan", 0.9),
                   position=Vec3(self.x + buf.col * cw - cw * 0.1, self.y - buf.row * lh, -0.03),
                   scale=(cw * 0.15, lh * 0.95))

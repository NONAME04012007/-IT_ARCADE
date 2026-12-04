"""Java execution for Java Debugger.

Compiles and runs the player's `Main` class with the real JDK when it is safe to do so.

IMPORTANT: this is a best-effort safeguard, NOT a true sandbox. Protections: a static scan that
rejects code touching files, processes, the network, reflection or System.exit; a private temp
directory; a timeout; capped output; no stdin; -Xmx64m. If the JDK is missing, or the program runs as
root (where a real process could do real damage), the runner uses a clearly labelled FALLBACK
validation that only pattern-checks the code. Set IT_ARCADE_ALLOW_ROOT_JAVA=1 to override the root rule
(used by the automated tests).
"""
import os
import re
import shutil
import subprocess
import tempfile
import threading

MAX_OUTPUT = 4000
COMPILE_TIMEOUT = 20
RUN_TIMEOUT = 5
MAX_CODE_CHARS = 6000

DENYLIST = [
    (r"\bRuntime\b", "Runtime"), (r"\bProcessBuilder\b", "ProcessBuilder"), (r"\bProcess\b", "Process"),
    (r"java\s*\.\s*io\b", "java.io"), (r"java\s*\.\s*nio\b", "java.nio"), (r"java\s*\.\s*net\b", "java.net"),
    (r"import\s+java\s*\.\s*io", "java.io"), (r"\bSystem\s*\.\s*exit\b", "System.exit"),
    (r"\bSystem\s*\.\s*(setSecurityManager|load|loadLibrary|getenv|setProperty|setOut|setErr|setIn)\b", "System.*"),
    (r"\bClass\s*\.\s*forName\b", "reflection"), (r"java\s*\.\s*lang\s*\.\s*reflect", "reflection"),
    (r"\bClassLoader\b", "ClassLoader"), (r"\bThread\b", "Thread"), (r"\bFile\w*\b", "File access"),
    (r"\bsun\s*\.", "sun.*"), (r"\bjdk\s*\.", "jdk.*"), (r"\bUnsafe\b", "Unsafe"),
]


def scan(code):
    """Return the list of blocked constructs found in `code` (empty = allowed)."""
    found = []
    stripped = re.sub(r'"(\\.|[^"\\])*"', '""', code)            # ignore text inside string literals
    stripped = re.sub(r"//[^\n]*|/\*.*?\*/", "", stripped, flags=re.S)
    for pat, name in DENYLIST:
        if re.search(pat, stripped) and name not in found:
            found.append(name)
    return found


def clean_stderr(text):
    return "\n".join(l for l in text.splitlines()
                     if not l.startswith("Picked up ") and "JAVA_TOOL_OPTIONS" not in l)


class Result:
    def __init__(self, status, stdout="", message="", mode="java", passed=False):
        self.status, self.stdout, self.message, self.mode, self.passed = status, stdout, message, mode, passed

    def __repr__(self):
        return f"Result({self.status!r}, passed={self.passed}, mode={self.mode})"


class JavaRunner:
    def __init__(self):
        self.javac = shutil.which("javac")
        self.java = shutil.which("java")
        self._thread = None
        self._result = None

    # ---- capabilities --------------------------------------------------
    @property
    def has_jdk(self):
        return bool(self.javac and self.java)

    def real_execution_allowed(self):
        if not self.has_jdk:
            return False
        if hasattr(os, "geteuid") and os.geteuid() == 0 and os.environ.get("IT_ARCADE_ALLOW_ROOT_JAVA") != "1":
            return False
        return True

    def mode_label(self):
        if self.real_execution_allowed():
            return "Real Java (javac) - guarded, not a full sandbox"
        return "FALLBACK VALIDATION (pattern check only; real Java not run)"

    # ---- synchronous API ---------------------------------------------------
    def check(self, code, expected, need=(), ban=()):
        """Compile + run and compare stdout with `expected` (or fall back)."""
        if len(code) > MAX_CODE_CHARS:
            return Result("blocked", message="Your code is too long for this challenge.")
        blocked = scan(code)
        if blocked:
            return Result("blocked", message="Blocked for safety: " + ", ".join(blocked) +
                          ". This game only runs simple programs.")
        if not self.real_execution_allowed():
            return self._fallback(code, need, ban)
        return self._real(code, expected)

    def _fallback(self, code, need, ban):
        missing = [p for p in need if not re.search(p, code)]
        banned = [p for p in ban if re.search(p, code)]
        ok = not missing and not banned and bool(need or ban)
        msg = "FALLBACK VALIDATION: the code looks right." if ok else \
            "FALLBACK VALIDATION: the expected fix was not found yet."
        return Result("fallback_ok" if ok else "fallback_fail", message=msg, mode="fallback", passed=ok)

    def _real(self, code, expected):
        tmp = tempfile.mkdtemp(prefix="itarcade_")
        try:
            with open(os.path.join(tmp, "Main.java"), "w", encoding="utf-8") as f:
                f.write(code)
            try:
                c = subprocess.run([self.javac, "-nowarn", "Main.java"], cwd=tmp, capture_output=True, text=True,
                                   timeout=COMPILE_TIMEOUT, stdin=subprocess.DEVNULL)
            except subprocess.TimeoutExpired:
                return Result("timeout", message="Compilation took too long.")
            if c.returncode != 0:
                err = clean_stderr(c.stderr).replace(tmp + os.sep, "")
                return Result("compile_error", message=err[:MAX_OUTPUT])
            return self._execute(tmp, expected)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _execute(self, tmp, expected):
        p = subprocess.Popen([self.java, "-Xmx64m", "-Xss512k", "-cp", tmp, "Main"], cwd=tmp,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = [], []

        def pump(stream, sink):
            total = 0
            for chunk in iter(lambda: stream.read(256), b""):
                if total < MAX_OUTPUT:
                    sink.append(chunk[:MAX_OUTPUT - total])
                total += len(chunk)
        threads = [threading.Thread(target=pump, args=(p.stdout, out), daemon=True),
                   threading.Thread(target=pump, args=(p.stderr, err), daemon=True)]
        for t in threads:
            t.start()
        try:
            p.wait(timeout=RUN_TIMEOUT)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            for t in threads:
                t.join(1)
            return Result("timeout", stdout=b"".join(out).decode("utf-8", "replace"),
                          message=f"Time limit exceeded ({RUN_TIMEOUT}s). Do you have an infinite loop?")
        for t in threads:
            t.join(2)
        stdout = b"".join(out).decode("utf-8", "replace")
        stderr = clean_stderr(b"".join(err).decode("utf-8", "replace"))
        if p.returncode != 0:
            return Result("runtime_error", stdout=stdout, message=stderr[:MAX_OUTPUT] or "The program crashed.")
        ok = stdout.replace("\r\n", "\n") == expected
        return Result("ok" if ok else "wrong_output", stdout=stdout, passed=ok,
                      message="Output matches." if ok else "The program ran, but the output is not what the task expects.")

    # ---- asynchronous API (UI thread never blocks) ------------------------------
    @property
    def busy(self):
        return self._thread is not None and self._thread.is_alive()

    def submit(self, code, expected, need=(), ban=()):
        if self.busy:
            return False
        self._result = None

        def work():
            try:
                self._result = self.check(code, expected, need, ban)
            except Exception as exc:          # never let a worker die silently
                self._result = Result("runtime_error", message=f"Runner error: {exc}")
        self._thread = threading.Thread(target=work, daemon=True)
        self._thread.start()
        return True

    def poll(self):
        """Return the finished Result once, else None."""
        if self._thread is not None and not self._thread.is_alive() and self._result is not None:
            r, self._result, self._thread = self._result, None, None
            return r
        return None

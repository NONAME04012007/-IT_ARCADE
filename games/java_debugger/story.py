"""Java Debugger: story and level text (data only)."""

INFO = {
    "id": "java_debugger",
    "number": 7,
    "title": "JAVA DEBUGGER",
    "subtitle": "THE CODE REPAIR LAB",
    "category": "Programming and Debugging",
    "gameplay": "Code Editing / Debugging / Problem Solving",
    "theme": {"bg": "#10061c", "primary": "#a855f7"},
    "difficulty_notes": ("Beginner: three failed runs before you may give up.  Intermediate: three.  "
                         "Expert: five, and hints give less away."),
    "story": [
        "Deep inside the DIGITAL CITY software labs, programs are crashing. Tiny digital bugs have crawled "
        "into the source code, and nothing compiles any more.",
        "You are a debugging engineer. Each challenge gives you a short Java program with a bug. Read the "
        "error messages, find the problem, fix the code and run it again.",
        "Fix every bug in the lab and learn how real developers read errors, reason about code and test "
        "their fixes.",
    ],
    "characters": [
        ("DEBUG ENGINEER", "You: a developer with a code editor and a compiler."),
        ("COMPILER BOT", "A helper that reads error messages aloud and offers hints."),
        ("THE BUGS", "Syntax slips, logic errors and runtime crashes hiding in the code."),
    ],
    "objective": ("Edit each program so that it compiles and prints exactly the target output shown beside the code. "
                  "Click where you want to edit, type your fix, then press RUN to test it."),
    "controls": [
        "Click a code line to place the cursor, then type. Arrow keys move; Enter adds a line; Tab indents",
        "Backspace/Delete remove characters. The target output is shown in the OUTPUT panel.",
        "F5 or RUN: compile and run.  F1 or HINT: reveal the next hint.  RESET: restore the original code",
        "ESC: pause",
    ],
    "rules": [
        "Fix on the 1st run: 100.  2nd run: 75.  3rd or later: 50.  Any hint used on that challenge: 25.",
        "Finish a level without hints or giving up for a +100 bonus.",
        "After 3 failed runs you may GIVE UP to see the solution (no points for that challenge).",
        "Your code is run with a time limit, an output limit and a safety scan. Programs that touch files, "
        "the network or other processes are blocked.",
    ],
    "levels": [
        {"name": "Syntax Basics", "target_time": 240,
         "brief": "COMPILER BOT: \"Five small programs will not compile. Read the error and fix the syntax.\"",
         "edu": "Compilers report syntax errors with a line number. Fix the first error, then run again."},
        {"name": "Logic Errors", "target_time": 300,
         "brief": "COMPILER BOT: \"These compile, but print the wrong answer. Find the logic bug.\"",
         "edu": "Logic errors do not stop the compiler. Compare the actual output with the expected output."},
        {"name": "Variables and Types", "target_time": 300,
         "brief": "COMPILER BOT: \"Types, scope and Strings. Watch what each variable holds.\"",
         "edu": "Types and scope decide what a variable can hold and where it can be used."},
        {"name": "Methods and Arrays", "target_time": 360,
         "brief": "COMPILER BOT: \"Methods and arrays: some crash while running. Read the exception.\"",
         "edu": "Runtime exceptions show a stack trace that names the problem and the line."},
        {"name": "Final Debug", "target_time": 420,
         "brief": "COMPILER BOT: \"Two larger programs. Fix every bug, compile errors first.\"",
         "edu": "Debug in order: compile errors, runtime errors, then logic errors. One at a time."},
    ],
    "ending": "Every program compiles and runs. The bugs are gone, and you debug like a real developer.",
}

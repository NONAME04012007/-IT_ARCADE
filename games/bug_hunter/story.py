"""Bug Hunter: story, characters, level text and educational content (data only)."""

INFO = {
    "id": "bug_hunter",
    "number": 1,
    "title": "BUG HUNTER",
    "subtitle": "THE DIGITAL INFECTION",
    "category": "Software Development and Debugging",
    "gameplay": "3D Action Arcade / Collection",
    "theme": {"bg": "#0a0f33", "primary": "#3b82f6"},
    "difficulty_notes": ("Beginner: slower bugs, fewer at once.  Intermediate: normal speed.  "
                         "Expert: faster bugs, more at once, quicker spawns."),
    "story": [
        "The year is 2089. Humanity runs on CYBERCORE, an interconnected digital environment that "
        "carries communication, storage, artificial intelligence and essential technology.",
        "After a mysterious event called THE ZERO-DAY GLITCH, an experimental maintenance program "
        "malfunctioned during an update. Its corrupted instructions replicated across CyberCore, "
        "creating GLITCH BUGS that damage virtual environments and threaten the central system.",
        "E.V.A. activates PATCH-07, an emergency maintenance robot with a QUANTUM CAPTURE NET. "
        "Travel through the infected sectors, capture the bugs, restore damaged components and "
        "uncover the origin of the infection: a forgotten program called NULL, built to find and "
        "repair errors, whose corrupted code now generates them instead.",
    ],
    "characters": [
        ("PATCH-07", "A compact white metallic robot with cyan eyes, blue energy details and a Quantum Capture Net. You."),
        ("E.V.A.", "Electronic Virtual Administrator. Gives mission instructions, warnings and story updates."),
        ("NULL", "The abandoned maintenance protocol behind the infection. The central mystery."),
        ("GLITCH BUGS", "Basic, Speed, Hopper, Armored and Elite bugs. Each one behaves differently."),
    ],
    "objective": ("Capture glitch bugs before they escape CyberCore. You have 3 lives; each escaped bug "
                  "costs one. Complete each sector's objectives to restore the system."),
    "controls": [
        "W / A / S / D: move (relative to the camera)    Shift: run",
        "Mouse (or Q / E): rotate the camera",
        "SPACE: swing the Quantum Capture Net in front of you (short cooldown)",
        "ESC: pause",
    ],
    "rules": [
        "Points: Basic 10, Speed 15, Hopper 20, Armored 25, Elite 40. Finishing a level: +50.",
        "Armored and Elite bugs take more than one net hit to capture.",
        "An enemy can only score once. Bugs that reach the edge of the sector escape and cost a life.",
        "Level 2+: capture bugs near a processing terminal to restore it. Later levels: pick up the "
        "system fragments that special bugs drop. Level 5 ends with the restoration sequence.",
    ],
    "levels": [
        {"name": "The Digital City", "target_time": 120,
         "brief": ("E.V.A.: \"Welcome, PATCH-07. Learn the controls, then capture 10 basic bugs to "
                   "establish a connection to CyberCore.\"  Neon buildings, binary numbers and glowing "
                   "platforms surround you."),
         "edu": ("A bug is a mistake in software that makes it behave unexpectedly. Finding bugs early, "
                 "while the program is small, is far cheaper than fixing them after release.")},
        {"name": "The Motherboard District", "target_time": 180,
         "brief": ("E.V.A.: \"Faster bugs ahead, and the circuits are in the way. Capture bugs while "
                   "standing near a processing terminal to power it. Restore all three.\""),
         "edu": ("Debugging means reproducing a problem, isolating where it happens, and fixing it. "
                 "Obstacles in the game stand for the hidden interactions that make real bugs hard to isolate.")},
        {"name": "The Server Vault", "target_time": 240,
         "brief": ("E.V.A.: \"Special enemies carry system fragments. Capture Hopper and Armored bugs, "
                   "then collect 3 fragments. They may reveal the unknown program behind this.\""),
         "edu": ("Error detection relies on logs and error messages. Fragments are like log entries: "
                 "individually small, together they show what really happened.")},
        {"name": "The Corrupted Core", "target_time": 270,
         "brief": ("E.V.A.: \"Advanced bugs, and the code itself is breaking. Collect the remaining "
                   "4 fragments. The origin of the infection is close: NULL.\""),
         "edu": ("Software maintenance is ongoing work: even correct code breaks when its environment "
                 "changes. Careful testing after every change stops old bugs coming back (regression testing).")},
        {"name": "The Final System Restoration", "target_time": 300,
         "brief": ("E.V.A.: \"This is it. Capture everything NULL throws at us, recover 5 fragments, "
                   "then stand on the reactor pad to start the restoration sequence.\""),
         "edu": ("Testing is the immune system of software. Automated tests, code review and monitoring "
                 "together catch problems before users do.")},
    ],
    "ending": ("CYBERCORE RESTORED. NULL was built to repair errors, but a single uncaught bug in its own "
               "update let it multiply them. Lesson: even the program that finds bugs must be tested."),
}

BUG_LESSONS = {
    "basic": [
        "Basic Bug captured: a simple syntax slip. Compilers and linters catch these before the program even runs.",
        "Typos like a missing bracket are the most common bugs, and the cheapest to fix.",
        "Reading the error message carefully usually points straight to the line that needs fixing.",
    ],
    "speed": [
        "Speed Bug captured: it only appears under load. Performance bugs often show up only with real traffic.",
        "Timing problems are hard to catch because they depend on when things happen, not just what happens.",
        "Profiling measures where a program spends its time, so you fix the real slow spot.",
    ],
    "hopper": [
        "Hopper Bug captured: it jumps around. Intermittent bugs appear and vanish, so reproducing them is the key.",
        "A bug you can't reproduce is a bug you can't fix. Note the exact steps that trigger it.",
        "Logging helps track bugs that only happen sometimes.",
    ],
    "armored": [
        "Armored Bug captured: it resisted the first hit. Deep logic errors need several tests to expose them.",
        "Some bugs are protected by other code around them. Test each part on its own to isolate them.",
        "Fixing one layer of a problem can reveal the next. Re-test after every fix.",
    ],
    "elite": [
        "Elite Bug captured: it dodged and blinked. Security and concurrency bugs are the hardest to pin down.",
        "The worst bugs combine several small faults. Fix them one at a time and verify each fix.",
        "Code review by a second person catches subtle bugs the author is blind to.",
    ],
}

EVA_LINES = {
    "intro": ["E.V.A.: Systems online, PATCH-07. Bugs detected.",],
    "life_lost": "E.V.A.: A bug escaped CyberCore! Integrity dropping.",
    "terminal": "E.V.A.: Processing terminal restored.",
    "fragment": "E.V.A.: System fragment recovered. Analysing...",
    "null_hint": "E.V.A.: The fragments mention a program named NULL...",
    "null_reveal": "E.V.A.: NULL was built to FIX errors. Its corrupted update is creating them.",
    "reactor": "E.V.A.: All fragments recovered. Stand on the reactor pad to begin restoration!",
}

"""Code Runner: story and level text (data only)."""

INFO = {
    "id": "code_runner",
    "number": 9,
    "title": "CODE RUNNER",
    "subtitle": "THE RUN TO THE GATE",
    "category": "Information Technology / Platform Adventure",
    "gameplay": "2D Side-Scrolling Pixel Platformer",
    "theme": {"bg": "#4aa3ff", "primary": "#34d399"},
    "difficulty_notes": ("Beginner: 5 lives, easier jumps, slower hazards and platforms.  "
                         "Intermediate: 4 lives, moderate movement and hazards.  "
                         "Expert: 3 lives, faster hazards, wider gaps and trickier layouts."),
    "story": [
        "BYTE is a first-year IT student with a heavy backpack and a big exam: the CyberCore "
        "certificate. To pass, BYTE has to run through five zones of the digital world, from the "
        "campus all the way to the Digital World itself.",
        "Along the way, loose computer parts lie everywhere: coins, USB drives, RAM modules, "
        "processor chips and rare data crystals. Collecting them earns points for the final score.",
        "Careful: gaps, sparks, bugs and virus orbs stand in the way. Reach the finish gate of each "
        "zone to unlock the next one.",
    ],
    "characters": [
        ("BYTE", "The IT student with the backpack. Fast, a good jumper and not afraid of bugs."),
        ("PROFESSOR PIXEL", "Your guide. Explains each zone and the IT parts you collect."),
        ("THE BUGS", "Little crawling bugs. Jump on top of them to squash them, but never run into them."),
    ],
    "objective": ("Run and jump to the finish gate of each level. Collect IT items for points, "
                  "avoid gaps and hazards, and keep your lives. Reach the gate to complete the level."),
    "controls": [
        "A / LEFT ARROW: move left (hold to keep running)",
        "D / RIGHT ARROW: move right (hold to keep running)",
        "SPACE: jump (you can press a moment early or late at a ledge)",
        "ESC: pause",
    ],
    "rules": [
        "Collect: Computer Coin 10, USB Drive 25, RAM Module 40, Processor Chip 60, Data Crystal 100.",
        "Jump on a bug from above to squash it for +100. Touching it from the side costs a life.",
        "Falling into a gap or touching sparks, orbs or flames costs a life and a 25 point penalty; "
        "you restart at the last checkpoint flag.",
        "Moving platforms carry you. Falling platforms drop shortly after you land on them.",
        "Finishing quickly gives a time bonus and every life you have left is worth 50 points.",
    ],
    "levels": [
        {"name": "IT Campus", "target_time": 60,
         "brief": "PROFESSOR PIXEL: \"Welcome to the campus! Learn to run and jump. Gaps and a few sparks are all you meet here.\"",
         "edu": "A computer is built from parts: the processor (CPU) thinks, RAM holds what is running now, and storage such as a USB drive keeps files safe."},
        {"name": "Hardware Factory", "target_time": 75,
         "brief": "PROFESSOR PIXEL: \"This is where components are made. Ride the moving platforms and move before the plates fall.\"",
         "edu": "Hardware is assembled from many small components: chips, memory modules and circuit boards. They only work when every part is connected correctly."},
        {"name": "Software City", "target_time": 90,
         "brief": "PROFESSOR PIXEL: \"Skyscrapers of code! Climb the towers and squash the bugs on the way.\"",
         "edu": "Software is a set of instructions. Bugs are mistakes in those instructions, and developers find and fix them with testing and debugging."},
        {"name": "Cybersecurity Zone", "target_time": 105,
         "brief": "PROFESSOR PIXEL: \"Firewalls and viruses! Time your jumps around the flames and orbs.\"",
         "edu": "A firewall blocks unwanted network traffic, while malware such as viruses tries to damage or spy on a system. Good security needs both software and careful habits."},
        {"name": "Digital World", "target_time": 135,
         "brief": "PROFESSOR PIXEL: \"The last zone: everything you learned, all at once. The gate is at the end of the grid!\"",
         "edu": "The digital world links hardware, software, networks and security. Mastering each one makes you a well-rounded IT professional."},
    ],
    "ending": ("CERTIFICATE UNLOCKED! BYTE crossed the Digital World and passed the CyberCore exam. "
               "Congratulations, runner!"),
}

"""Hardware Hero: story and level text (data only)."""

INFO = {
    "id": "hardware_hero",
    "number": 3,
    "title": "HARDWARE HERO",
    "subtitle": "THE MISSION TO REBUILD TECH CITY",
    "category": "Computer Hardware and Computer Architecture",
    "gameplay": "3D Exploration / Component Identification / Assembly",
    "theme": {"bg": "#0c2a2e", "primary": "#34d399"},
    "difficulty_notes": ("Beginner: all slots are outlined and labelled, wrong clicks get gentle feedback.  "
                         "Intermediate: only slots that fit the selected part glow.  "
                         "Expert: no slot highlights; you must know where each part goes."),
    "story": [
        "You are a newly recruited computer hardware technician in futuristic TECH CITY. An unexpected "
        "power surge damaged several computer systems. Workstations stopped because internal components "
        "are missing, disconnected, damaged or incorrectly installed.",
        "Professor Circuit recruits you to restore the systems: explore the facility, identify the "
        "components, understand their functions, and assemble working computers.",
        "Your final mission: rebuild the central workstation that controls the whole facility and "
        "bring TECH CITY back online.",
    ],
    "characters": [
        ("TECH-01", "You. Equipped with a component scanner, a repair toolkit, a holographic assembly interface and technician gloves."),
        ("PROFESSOR CIRCUIT", "Chief hardware engineer. Explains each component."),
        ("SPARK", "A floating diagnostic robot that points out missing or incorrectly installed parts."),
    ],
    "objective": ("Level 1: identify components. Level 2: place parts on the motherboard. Levels 3-4: match "
                  "components to their jobs. Level 5: assemble a complete, compatible computer."),
    "controls": [
        "Mouse: click 3D components to select them (they grow when you hover)",
        "Assembly: click a part (in the 3D tray or the list), then click the glowing slot where it belongs",
        "Q / E: rotate the part you are holding",
        "H: hint (-10 points)    ESC: pause",
    ],
    "rules": [
        "Correct identification +50.  Correct function match +50.  Correct installation +100.",
        "Assembly with no mistakes: +150 bonus.  Incorrect placement -20.  Hint -10.",
        "Incompatible parts cannot be installed: the game explains the mismatch.",
        "The motherboard must be installed before any other part.",
    ],
    "levels": [
        {"name": "The Component Lab", "target_time": 120,
         "brief": "PROFESSOR CIRCUIT: \"Welcome to the lab! Find each component I name or describe. Click it on the shelf.\"",
         "edu": "Every computer is built from a few core parts: CPU, RAM, motherboard, GPU, storage, power supply and cooling."},
        {"name": "The Motherboard Workshop", "target_time": 150,
         "brief": "PROFESSOR CIRCUIT: \"The motherboard is already in the case. Learn where the CPU, RAM, GPU and SSD connect.\"",
         "edu": "The motherboard connects all components. The CPU sits in its socket, RAM in memory slots, the GPU in a PCIe slot, and an SSD in an M.2 or SATA connector."},
        {"name": "The Processing Center", "target_time": 120,
         "brief": "PROFESSOR CIRCUIT: \"Match each processing component to its job: click the part, then the description.\"",
         "edu": "The CPU processes instructions, RAM temporarily holds data for running programs, the GPU processes graphics, and the motherboard connects everything."},
        {"name": "The Storage Facility", "target_time": 120,
         "brief": "PROFESSOR CIRCUIT: \"Storage is not memory! Match each device to its purpose.\"",
         "edu": "SSDs and HDDs keep data when power is off (persistent). RAM is fast but forgets everything when power is lost (volatile)."},
        {"name": "The Master Build", "target_time": 240,
         "brief": "PROFESSOR CIRCUIT: \"Build the central workstation. Beware: some parts in the tray are incompatible with this motherboard (AM5 socket, DDR5 memory).\"",
         "edu": "Compatibility matters: the CPU socket and memory type must match the motherboard, otherwise the parts physically or electrically cannot work together."},
    ],
    "ending": ("TECH CITY RESTORED. The central workstation boots, the grid powers up, and every system "
               "comes back online. You are a Hardware Hero."),
}

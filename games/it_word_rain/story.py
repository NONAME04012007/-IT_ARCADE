"""IT Word Rain: story and level text (data only)."""

INFO = {
    "id": "it_word_rain",
    "number": 8,
    "title": "IT WORD RAIN",
    "subtitle": "THE DATA STORM",
    "category": "Information Technology / Typing Practice",
    "gameplay": "2D Typing / Reaction / Vocabulary",
    "theme": {"bg": "#060d2b", "primary": "#22d3ee"},
    "difficulty_notes": ("Beginner: short IT words, slow rain, few words at once, 5 lives.  "
                         "Intermediate: medium words, moderate speed, 4 lives.  "
                         "Expert: advanced terminology, fast rain, many words at once, 3 lives."),
    "story": [
        "A DATA STORM has hit the CyberCore network. Instead of water, the sky is raining IT terms: "
        "hardware parts, software tools, network words and security warnings, all falling toward "
        "the server floor.",
        "Every word that reaches the floor corrupts a piece of the system. The only way to clear "
        "the storm is to type each term, spelled correctly, before it lands.",
        "Keep your fingers fast and your spelling sharp. Every term you type is a term you now know.",
    ],
    "characters": [
        ("OPERATOR KEY", "You. A network operator with a keyboard wired straight into the storm shield."),
        ("SYSTEM CORE", "The CyberCore server. It has limited integrity (your lives) and cannot take many hits."),
        ("THE STORM", "A swarm of falling terms. Longer and harder words are worth more points."),
    ],
    "objective": ("Type each falling IT word completely and correctly on your physical keyboard "
                  "before it reaches the red line at the bottom. Complete the target number of words "
                  "in each level without losing all of your lives."),
    "controls": [
        "Keyboard: type the word you want to clear (upper or lower case both work)",
        "BACKSPACE: delete the last character you typed",
        "A word is locked when you type its first letters; the lowest matching word is chosen",
        "ESC: pause",
    ],
    "rules": [
        "A finished word is worth 10 points per letter, plus extra for harder words and for clearing it early.",
        "A word that reaches the bottom costs 1 life. When all lives are gone the level fails.",
        "A wrong key lowers your typing accuracy but never deletes what you already typed.",
        "Finish with lives left for a bonus, and with 95% accuracy or better for another bonus.",
    ],
    "levels": [
        {"name": "Computer Basics", "target_time": 75,
         "brief": "OPERATOR KEY: \"Warm up. The first drops are short everyday computer words. Clear the target number of words.\"",
         "edu": "Computers are made of hardware you can touch and software you can run. Knowing everyday terms like browser, folder and download is the start of IT literacy."},
        {"name": "Hardware Challenge", "target_time": 90,
         "brief": "OPERATOR KEY: \"Hardware terms are falling: processors, memory and storage. Spell them right before they land.\"",
         "edu": "The CPU processes instructions, RAM holds data in use, and an SSD stores data permanently. A GPU handles graphics and parallel work."},
        {"name": "Software and Programming", "target_time": 105,
         "brief": "OPERATOR KEY: \"Programming words now. Variables, functions and algorithms are coming down fast.\"",
         "edu": "A compiler translates source code into machine code. Variables store data, functions group instructions and algorithms are step-by-step solutions."},
        {"name": "Networking and Cybersecurity", "target_time": 120,
         "brief": "OPERATOR KEY: \"Routers, protocols and threats. Clear them before the network is compromised.\"",
         "edu": "A firewall filters network traffic, encryption protects data, and phishing tricks people into giving away secrets. Strong passwords and authentication keep accounts safe."},
        {"name": "IT Expert Challenge", "target_time": 135,
         "brief": "OPERATOR KEY: \"Everything at once: advanced terms from every field. This is the final storm.\"",
         "edu": "Experts connect hardware, software, networks and security: virtualization, containers and load balancing keep modern services running safely."},
    ],
    "ending": ("THE STORM HAS PASSED. The CyberCore server is safe and the sky is clear. "
               "You typed your way through the whole IT vocabulary, operator!"),
}

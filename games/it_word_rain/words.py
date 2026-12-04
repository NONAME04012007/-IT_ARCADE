"""IT Word Rain: the IT vocabulary, grouped by level (data only, no engine code).

Every level has its own pool. Words are classified by length into
  short  (<= 6 characters), medium (7-9) and long (>= 10, includes multi-word terms),
and the difficulty decides how often each class is drawn (see rain_logic.CLASS_WEIGHTS).
"""

LEVEL_WORDS = {
    # 1 - COMPUTER BASICS
    1: [
        "mouse", "screen", "laptop", "file", "folder", "click", "cursor", "icon", "print", "email",
        "data", "drive", "cloud", "power", "menu", "save", "copy", "paste", "tablet", "digital",
        "keyboard", "monitor", "computer", "internet", "desktop", "printer", "software", "hardware",
        "download", "browser", "website", "shutdown", "wireless", "document", "storage",
        "technology", "information", "application", "Operating System", "Web Browser",
        "Search Engine", "Desktop Icon", "Computer Mouse", "File Explorer", "Programming",
    ],
    # 2 - HARDWARE CHALLENGE
    2: [
        "RAM", "SSD", "GPU", "CPU", "mouse", "fan", "chip", "port", "cable", "disk", "USB", "HDMI",
        "BIOS", "ROM", "cache", "board", "keyboard", "monitor", "processor", "speaker", "webcam",
        "battery", "graphics", "storage", "scanner", "printer", "circuit", "heatsink", "firmware",
        "capacitor", "resistor", "bluetooth", "motherboard", "Power Supply", "Hard Drive",
        "Graphics Card", "Solid State Drive", "Cooling Fan", "Memory Module", "Expansion Slot",
        "Optical Drive", "Touch Screen", "Computer",
    ],
    # 3 - SOFTWARE AND PROGRAMMING
    3: [
        "Linux", "Python", "loop", "Java", "code", "bug", "array", "class", "byte", "debug",
        "syntax", "string", "float", "input", "output", "stack", "queue", "Git", "Windows",
        "compiler", "variable", "function", "database", "algorithm", "interface", "program",
        "boolean", "integer", "library", "recursion", "debugger", "iterator", "terminal",
        "framework", "compile", "application", "programming", "Operating System", "Source Code",
        "Object Oriented", "Version Control", "Machine Code", "Data Structure", "Control Structure",
        "Exception Handling",
    ],
    # 4 - NETWORKING AND CYBERSECURITY
    4: [
        "router", "server", "VPN", "LAN", "WAN", "DNS", "HTTP", "HTTPS", "port", "hash", "virus",
        "spam", "token", "WiFi", "proxy", "ping", "trojan", "worm", "patch", "cipher", "Ethernet",
        "protocol", "firewall", "malware", "phishing", "password", "bandwidth", "spyware",
        "antivirus", "gateway", "latency", "backdoor", "botnet", "spoofing", "encryption",
        "authentication", "vulnerability", "ransomware", "IP Address", "Firewall Rule",
        "Network Switch", "Two Factor", "Brute Force", "Social Engineering", "Denial of Service",
    ],
    # 5 - IT EXPERT CHALLENGE
    5: [
        "kernel", "cache", "heap", "API", "SQL", "JSON", "XML", "regex", "thread", "mutex",
        "hash", "proxy", "query", "schema", "shell", "SSH", "TCP", "UDP", "algorithm", "virtual",
        "container", "cluster", "encrypt", "latency", "firmware", "protocol", "database",
        "compiler", "scalable", "parallel", "pipeline", "bandwidth", "hypervisor", "kubernetes",
        "virtualization", "Cloud Computing", "Machine Learning", "Load Balancer", "Version Control",
        "Operating System", "Data Encryption", "Penetration Test", "Zero Day Exploit",
        "Distributed System", "Authentication", "Vulnerability", "Cybersecurity", "Infrastructure",
    ],
}

# Words the specification asks for by name; kept here so a test can prove they are all present.
REQUIRED_WORDS = [
    "Keyboard", "Monitor", "Processor", "Motherboard", "RAM", "SSD", "GPU", "Mouse",
    "Windows", "Linux", "Python", "Compiler", "Application", "Operating System",
    "Router", "Server", "Ethernet", "IP Address", "Protocol", "Bandwidth", "Firewall",
    "Variable", "Function", "Database", "Algorithm", "Syntax", "Interface", "Loop",
    "Encryption", "Malware", "Phishing", "Authentication", "Password", "Vulnerability",
    "Internet", "Technology", "Computer", "Information", "Digital", "Programming",
]


def word_class(word):
    """'short' | 'medium' | 'long' by number of characters."""
    n = len(word)
    return "short" if n <= 6 else ("medium" if n <= 9 else "long")


def pool(level, cls=None):
    """Words of a level (optionally of one length class)."""
    words = LEVEL_WORDS[level]
    return [w for w in words if cls is None or word_class(w) == cls]


def all_words():
    seen = set()
    for words in LEVEL_WORDS.values():
        seen.update(w.lower() for w in words)
    return seen

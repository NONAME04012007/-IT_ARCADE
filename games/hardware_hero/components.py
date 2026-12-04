"""Component data (technically accurate, pure Python)."""

PARTS = {
    "cpu": dict(name="CPU (Processor)", short="CPU", size=(0.7, 0.7, 0.12),
                function="Executes program instructions: the 'brain' that processes data."),
    "ram": dict(name="RAM (Memory)", short="RAM", size=(0.25, 1.0, 0.10),
                function="Temporarily stores data used by running programs; contents are lost when power is off."),
    "motherboard": dict(name="Motherboard", short="Motherboard", size=(2.6, 2.6, 0.10),
                        function="The main circuit board that connects all components and lets them communicate."),
    "gpu": dict(name="GPU (Graphics Card)", short="GPU", size=(2.0, 0.5, 0.30),
                function="Processes graphics and renders images to the display."),
    "ssd": dict(name="SSD (Solid State Drive)", short="SSD", size=(0.9, 0.3, 0.08),
                function="Persistent flash storage with no moving parts: fast, keeps data when power is off."),
    "hdd": dict(name="HDD (Hard Disk Drive)", short="HDD", size=(1.0, 0.7, 0.25),
                function="Persistent magnetic storage on spinning platters: large and inexpensive, but slower."),
    "psu": dict(name="PSU (Power Supply Unit)", short="PSU", size=(2.4, 0.9, 0.8),
                function="Converts mains AC electricity into the stable DC power every component needs."),
    "fan": dict(name="Cooling Fan", short="Fan", size=(0.9, 0.9, 0.15),
                function="Moves air across components to carry heat away and prevent overheating."),
}
ORDER = ["cpu", "ram", "motherboard", "gpu", "ssd", "hdd", "psu", "fan"]

# Level 1: alternate "by name" and "by description" prompts.
def identify_prompts():
    out = []
    for i, k in enumerate(ORDER):
        if i % 2 == 0:
            out.append((k, f"Click the {PARTS[k]['name']}."))
        else:
            out.append((k, f"Click the component that: {PARTS[k]['function'][0].lower() + PARTS[k]['function'][1:]}"))
    return out


# Levels 3 and 4: (part key, function card text)
MATCH_SETS = {
    3: [("cpu", "Processes program instructions."),
        ("ram", "Temporarily holds data for programs that are running."),
        ("gpu", "Processes graphics and draws the image on the screen."),
        ("motherboard", "Connects all components so they can communicate.")],
    4: [("ssd", "Fast flash storage, no moving parts; keeps files when powered off."),
        ("hdd", "Spinning magnetic platters: big, cheap capacity for archives."),
        ("ram", "Very fast but forgets everything when power is lost."),
        ("psu", "Not storage at all: it supplies electrical power to every part.")],
}

BOARD_SPEC = {"socket": "AM5", "memory": "DDR5"}


def _p(id, kind, label, spec="", ok=True, reason=""):
    return dict(id=id, kind=kind, label=label, spec=spec, ok=ok, reason=reason)


# Parts available in the tray per assembly level
TRAYS = {
    2: [_p("cpu_am5", "cpu", "CPU", "AM5"), _p("ram_ddr5", "ram", "RAM", "DDR5"),
        _p("gpu", "gpu", "Graphics Card", "PCIe"), _p("ssd", "ssd", "SSD", "M.2")],
    5: [_p("board", "motherboard", "Motherboard", "AM5 / DDR5"),
        _p("cpu_lga", "cpu", "CPU", "LGA1700", False,
           "This CPU uses an LGA1700 socket, but the motherboard has an AM5 socket. The pins and socket shape differ."),
        _p("cpu_am5", "cpu", "CPU", "AM5"),
        _p("ram_ddr4", "ram", "RAM", "DDR4", False,
           "DDR4 memory has a different notch and electrical design from the DDR5 slots on this board."),
        _p("ram_ddr5", "ram", "RAM", "DDR5"),
        _p("gpu", "gpu", "Graphics Card", "PCIe"), _p("ssd", "ssd", "SSD", "M.2"),
        _p("psu", "psu", "Power Supply", "ATX"), _p("fan", "fan", "Cooling Fan", "120 mm")],
}
REQUIRED_SLOTS = {2: ["cpu", "ram", "gpu", "ssd"],
                  5: ["motherboard", "cpu", "ram", "gpu", "ssd", "psu", "fan"]}
PREINSTALLED = {2: ["motherboard"], 5: []}

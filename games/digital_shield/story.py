"""Digital Shield: story and level text (data only)."""

INFO = {
    "id": "digital_shield",
    "number": 4,
    "title": "DIGITAL SHIELD",
    "subtitle": "THE LAST LINE OF DEFENSE",
    "category": "Cybersecurity and Network Protection",
    "gameplay": "3D Tower Defense / Strategy / Resource Management",
    "theme": {"bg": "#04101f", "primary": "#22d3ee"},
    "difficulty_notes": ("Beginner: slower threats, more network integrity and energy.  Intermediate: "
                         "standard.  Expert: faster threats, less integrity and energy."),
    "story": [
        "You are assigned to the CYBER DEFENSE COMMAND CENTER, a facility protecting the digital "
        "infrastructure of a technology city. The city depends on connected servers, communication "
        "systems and information services.",
        "Unusual digital activity is detected and unknown threats approach the network. Your mission: "
        "protect the network by activating defensive systems, configuring firewall rules, managing "
        "security resources and identifying suspicious traffic.",
        "As the campaign advances you discover outdated security configurations that must be "
        "strengthened to prevent compromise. Everything here is a simulation: threats are fictional "
        "indicators, never real malware.",
    ],
    "characters": [
        ("GUARDIAN-X", "You: a cyber defense specialist with a digital shield controller, monitoring device and firewall console."),
        ("COMMANDER SENTINEL", "Provides threat information and mission briefings."),
        ("THREAT UNITS", "Fictional indicators: suspicious traffic, malware indicators, unauthorized access attempts, unknown connections and data-integrity alerts."),
    ],
    "objective": ("Place defensive towers on the dark tiles to stop threats before they reach your server "
                  "nodes. After every wave, make firewall decisions on fictional traffic. If network "
                  "integrity reaches zero, the mission fails."),
    "controls": [
        "Mouse: click a toolbar button (or press 1-5) to pick a defense, then click a dark tile to build it",
        "SPACE: start the next wave",
        "H: hint (-10)    ESC: pause",
    ],
    "rules": [
        "Each blocked threat +20.  Each completed wave +100.  Each server node never breached +100.",
        "Firewall decisions: correct +50, incorrect -25.  Choose ALLOW, BLOCK or FLAG for review.",
        "Defenses cost energy. Energy trickles back and blocking threats earns more.",
        "Unauthorized-access threats are stealthy: only Filter, Monitoring or Scanner towers reveal them.",
    ],
    "levels": [
        {"name": "The Security Gateway", "target_time": 240,
         "brief": "COMMANDER SENTINEL: \"Welcome, Guardian. Learn the basics: place a Firewall Tower beside the path and stop the suspicious packets.\"",
         "edu": "A network is protected in layers. A firewall inspects traffic and blocks what the rules do not allow."},
        {"name": "The Firewall District", "target_time": 300,
         "brief": "COMMANDER SENTINEL: \"Malware indicators are slower but tough. Combine barriers and filters, and judge the traffic logs.\"",
         "edu": "Firewall rules decide to allow, block or flag traffic by source, destination and port. Good rules are specific and follow least privilege."},
        {"name": "The Server Defense", "target_time": 360,
         "brief": "COMMANDER SENTINEL: \"Three server nodes now. Unauthorized access attempts are stealthy: you need a Filter or Monitoring station to see them.\"",
         "edu": "Access control means only authorized users and systems reach a resource. Monitoring reveals attempts that would otherwise go unnoticed."},
        {"name": "The Advanced Threat", "target_time": 420,
         "brief": "COMMANDER SENTINEL: \"Fast unknown connections and complex patterns. Energy is tight, so choose your defenses carefully.\"",
         "edu": "Defense in depth combines several controls (firewalls, filters, monitoring, scanning) so one failure does not expose the network."},
        {"name": "The Final Defense", "target_time": 480,
         "brief": "COMMANDER SENTINEL: \"Everything is coming for the network core. Use every tool, and keep your configurations sharp.\"",
         "edu": "Security is a continuous process: monitor, detect, respond and keep configurations up to date. Outdated settings are a common weakness."},
    ],
    "ending": ("NETWORK RESTORED. The final wave is stopped and every server stays online. Your layered "
               "defenses and careful firewall rules kept the city connected."),
}

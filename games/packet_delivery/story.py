"""Packet Delivery: story and level text (data only)."""

INFO = {
    "id": "packet_delivery",
    "number": 6,
    "title": "PACKET DELIVERY",
    "subtitle": "THE LIVING NETWORK",
    "category": "Computer Networking",
    "gameplay": "3D Navigation / Routing / Networking Basics",
    "theme": {"bg": "#04141c", "primary": "#2dd4bf"},
    "difficulty_notes": ("Beginner: slower link failures and generous delivery times.  Intermediate: standard.  "
                         "Expert: longer outages and tight delivery times."),
    "story": [
        "Data packets travel through DIGITAL CITY's network every second, hopping between routers, "
        "switches and servers. A routing failure has scattered them, and messages are being lost.",
        "You are ROUTER-01, a courier program. Pick up each packet at its source device and carry it "
        "to its destination, choosing links wisely: some are congested, and some fail without warning.",
        "Along the way you will identify network devices and help switches decide where to send frames.",
    ],
    "characters": [
        ("ROUTER-01", "You: a small routing unit that carries packets from node to node."),
        ("NETWORK GUIDE NOVA", "An AI guide who explains devices and routing."),
        ("PACKET", "The data you deliver. Late packets are lost."),
    ],
    "objective": ("Deliver every packet to its destination along the lowest-cost route, identify devices "
                  "when asked, and answer switch table questions."),
    "controls": [
        "WASD / arrow keys: steer toward the link in that direction while at a node",
        "Mouse: click an adjacent node on the minimap to travel there; click a device to identify it",
        "ESC: pause",
    ],
    "rules": [
        "Delivery +100.  Lowest-cost route +50.  Device ID or switch answer +50.",
        "Sending a packet into a failed link -20.  Lost packet (timer ran out) -30.  Three lost packets fail the level.",
        "Link cost is shown on each link. Congested links (orange) cost double and slow you down.",
        "Flickering links (red) are about to fail.",
    ],
    "levels": [
        {"name": "The Local Network", "target_time": 120,
         "brief": "NOVA: \"One switch connects everything here. Identify the devices, then deliver the packets.\"",
         "edu": "A switch connects devices on one local network. Clients request data from servers."},
        {"name": "Router Junction", "target_time": 120,
         "brief": "NOVA: \"Routers connect networks. Compare link costs; orange links are congested.\"",
         "edu": "Routers pick paths between networks. Congestion makes a short path slower than a longer one."},
        {"name": "Switch Station", "target_time": 150,
         "brief": "NOVA: \"Switches use MAC address tables. Decide where each frame goes.\"",
         "edu": "A switch learns which MAC address lives on which port, and floods frames for unknown addresses."},
        {"name": "Network Maze", "target_time": 180,
         "brief": "NOVA: \"Links flicker and fail here. Watch the colours and plan a backup route.\"",
         "edu": "Networks need redundant paths so one failed link does not stop traffic."},
        {"name": "The Global Backbone", "target_time": 240,
         "brief": "NOVA: \"Two sites, one backbone. Everything you learned, at speed.\"",
         "edu": "The internet is many networks joined by routers, with redundancy and routing choosing the best path."},
    ],
    "ending": "Every packet arrives. The network is stable again, and you understand how data finds its way.",
}

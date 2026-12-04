"""Phishing Detective: story and level text (data only)."""

INFO = {
    "id": "phishing_detective",
    "number": 2,
    "title": "PHISHING DETECTIVE",
    "subtitle": "THE INBOX MYSTERY",
    "category": "Cybersecurity and Email Security",
    "gameplay": "3D Investigation / Detection / Decision-Making",
    "theme": {"bg": "#12061c", "primary": "#ff4d5e"},
    "difficulty_notes": ("Beginner: clear clues, no time limit, one clue is pre-marked for you.  "
                         "Intermediate: realistic mixed clues.  Expert: 45 seconds per email and "
                         "sender addresses stay hidden until you inspect them."),
    "story": [
        "You are a newly recruited investigator in the CYBER SECURITY INVESTIGATION UNIT. NOVA TECH "
        "reports suspicious messages in employee inboxes. Some pretend to be banks, delivery companies, "
        "school administrators or IT services, and many are fraudulent.",
        "They contain misleading links, suspicious attachments, fake login requests and unusual demands "
        "for confidential information. Your job: inspect each message, tell legitimate email from "
        "phishing, and stop information from being compromised.",
        "Your investigation will uncover OPERATION PHANTOM INBOX, a coordinated deception campaign. "
        "Find its pattern and protect NOVA TECH's communication system.",
    ],
    "characters": [
        ("DETECTIVE BYTE", "You. Equipped with a digital magnifying glass, a holographic email scanner and an investigation tablet."),
        ("AGENT LEXI", "Investigation supervisor. Gives instructions, hints and feedback."),
        ("THE PHANTOM", "The mysterious identity behind the fraudulent email campaign."),
    ],
    "objective": ("Inspect each email by clicking its parts (sender, subject, text, link, attachment). "
                  "Then classify it as LEGITIMATE or PHISHING. No single clue proves fraud: weigh the "
                  "whole context. All emails and links are fictional and safe; nothing is ever opened."),
    "controls": [
        "Mouse: click any part of the email to examine it with the magnifying glass",
        "Buttons: LEGITIMATE / PHISHING to submit your verdict, HINT for help",
        "TAB: hide / show the email panel to look around the headquarters",
        "ESC: pause",
    ],
    "rules": [
        "Correct classification +100.  Each real suspicious clue you find in a phishing email +25.",
        "Wrong classification -25.  Each hint -10.  A round with every email right: +100 bonus.",
        "Pass a level by classifying at least 60% of its emails correctly.",
        "Level 5 ends with an evidence-board report: name the pattern linking the campaign.",
    ],
    "levels": [
        {"name": "The First Report", "target_time": 150,
         "brief": "AGENT LEXI: \"Five messages came in. These have clear warning signs and short texts. Classify each one.\"",
         "edu": "Phishing tries to trick you into giving away passwords or money. Urgency, odd sender addresses, and requests for secrets are classic warning signs."},
        {"name": "The Fake Delivery", "target_time": 150,
         "brief": "AGENT LEXI: \"Fake delivery notices are everywhere. Check who really sent them and where their links really go.\"",
         "edu": "Always compare a link's displayed text with its real destination, and check the sender's actual domain, not just the display name."},
        {"name": "The Corporate Imposter", "target_time": 150,
         "brief": "AGENT LEXI: \"Someone is impersonating managers and administrators. Watch for unusual requests.\"",
         "edu": "Social engineering abuses trust and authority. Real leaders and IT teams do not ask for gift cards or passwords by email."},
        {"name": "The Phantom Campaign", "target_time": 200,
         "brief": "AGENT LEXI: \"These are sophisticated. Collect evidence: the Phantom may have left a pattern.\"",
         "edu": "Careful attackers copy real branding and wording. Look at the sender's real domain, unexpected attachments and requests for codes."},
        {"name": "The Final Investigation", "target_time": 220,
         "brief": "AGENT LEXI: \"Classify the final emails, study the evidence board, and submit your report on OPERATION PHANTOM INBOX.\"",
         "edu": "Campaigns leave patterns: shared domains, ticket formats and tricks. Reporting suspicious email helps protect everyone."},
    ],
    "ending": ("OPERATION PHANTOM INBOX EXPOSED. Every fake message pointed back to the same look-alike "
               "domain family. NOVA TECH's inboxes are safe again."),
}

LEXI_LINES = {
    "correct_phish": "Good catch. That one was a phishing attempt.",
    "correct_legit": "Right call. That message was legitimate; not every email is a trap.",
    "wrong": "Not quite. Review the explanation, then look at the whole context next time.",
}

"""Firewall configuration challenges: fictional traffic records and the policy that judges them.
All addresses are private (10.x) or reserved documentation ranges (192.0.2.x, 198.51.100.x,
203.0.113.x). Nothing here can reach a real network."""
import random

CORRECT, WRONG = 50, 25
ANSWERS = ("Allowed", "Blocked", "Flagged")

POLICY = [
    "1. ALLOW: staff (10.x) browsing the web (ports 80/443) and DNS (53); anyone visiting the public web server 10.0.0.5 on 80/443.",
    "2. BLOCK: outside hosts trying to reach internal services such as Telnet 23, SSH 22, SMB 445, RDP 3389, and any source on the known-bad list (198.51.100.66, 198.51.100.77).",
    "3. FLAG FOR REVIEW: unusual behaviour that is not clearly allowed or blocked: huge transfers, beacon-like patterns, floods, odd destinations.",
]


def R(src, dst, port, proto, note, answer, why):
    return dict(src=src, dst=dst, port=port, proto=proto, note=note, answer=answer, why=why)


RECORDS = [
    # allowed
    R("10.0.4.21", "203.0.113.10", 443, "HTTPS", "Employee loads an approved website.", "Allowed", "Staff web browsing on HTTPS is allowed by rule 1."),
    R("10.0.7.15", "10.0.0.53", 53, "DNS", "Workstation asks the internal DNS server for a name.", "Allowed", "Normal DNS lookups are required for the network to work."),
    R("10.0.2.33", "203.0.113.80", 80, "HTTP", "Employee browses a public site.", "Allowed", "Outbound web traffic on port 80 is allowed for staff."),
    R("203.0.113.25", "10.0.0.5", 443, "HTTPS", "A visitor loads the company website.", "Allowed", "The public web server is meant to accept web traffic from anyone."),
    R("10.0.6.40", "10.0.0.5", 80, "HTTP", "Intranet page request.", "Allowed", "Internal staff may use the web server."),
    R("192.0.2.14", "10.0.0.5", 443, "HTTPS", "A customer checks the product page.", "Allowed", "Public web traffic to the web server is expected."),
    # blocked
    R("198.51.100.23", "10.0.0.12", 3389, "RDP", "Remote desktop request from the internet.", "Blocked", "Outside hosts must not reach Remote Desktop: a common attack path."),
    R("203.0.113.99", "10.0.0.20", 23, "Telnet", "Unencrypted remote login attempt from outside.", "Blocked", "Telnet is unencrypted and outside access to it is blocked by rule 2."),
    R("198.51.100.66", "10.0.0.5", 443, "HTTPS", "Source appears on the known-bad list.", "Blocked", "Traffic from known-bad sources is blocked even on an allowed port."),
    R("192.0.2.77", "10.0.0.30", 445, "SMB", "File-sharing request from the internet.", "Blocked", "File sharing must never be exposed to the internet."),
    R("198.51.100.77", "10.0.0.5", 80, "HTTP", "Another known-bad source.", "Blocked", "Known-bad sources are blocked regardless of port."),
    R("203.0.113.7", "10.0.0.22", 22, "SSH", "SSH login attempt from an unknown outside host.", "Blocked", "Only authorised admins may use SSH, never unknown outside hosts."),
    # flagged
    R("10.0.5.12", "203.0.113.200", 443, "HTTPS", "2.3 GB uploaded at 3 AM to an unfamiliar host.", "Flagged", "Allowed port, but the volume and timing are suspicious: send for human review."),
    R("198.51.100.31", "10.0.0.5", 443, "HTTPS", "412 failed logins in one minute.", "Flagged", "Possible password-guessing: the port is allowed but the pattern needs investigation."),
    R("10.0.8.9", "203.0.113.45", 6667, "TCP", "Contacts an unknown server on an odd port every 30 seconds.", "Flagged", "Regular beacon-like contact can mean a compromised device: review it."),
    R("10.0.9.77", "10.0.0.53", 53, "DNS", "Thousands of lookups for random-looking names in a minute.", "Flagged", "DNS is allowed, but this volume and randomness are unusual."),
    R("203.0.113.140", "10.0.0.5", 443, "HTTPS", "50,000 requests in one minute from one source.", "Flagged", "A request flood may be a denial-of-service attempt: review before blocking real customers."),
    R("10.0.1.19", "192.0.2.150", 80, "HTTP", "Visits a site registered yesterday and downloads an .exe.", "Flagged", "A brand-new site serving executables is risky: flag it for review."),
]


def pick(level, rng=None, n=3):
    """Choose n records for a level, easier mix first."""
    rng = rng or random
    easy = [r for r in RECORDS if r["answer"] != "Flagged"]
    hard = [r for r in RECORDS if r["answer"] == "Flagged"]
    n_hard = {1: 0, 2: 1, 3: 1, 4: 2, 5: 2}[level]
    chosen = rng.sample(hard, n_hard) + rng.sample(easy, n - n_hard)
    rng.shuffle(chosen)
    return chosen


def evaluate(record, answer):
    """Returns (correct, points, explanation)."""
    ok = answer == record["answer"]
    return ok, (CORRECT if ok else -WRONG), f"Correct answer: {record['answer'].upper()}. {record['why']}"

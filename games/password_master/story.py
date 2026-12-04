"""Password Master: story and level text (data only)."""

INFO = {
    "id": "password_master",
    "number": 5,
    "title": "PASSWORD MASTER",
    "subtitle": "THE VAULT OF DIGITAL SECRETS",
    "category": "Information Security and Authentication",
    "gameplay": "3D Puzzle / Logic / Security Awareness",
    "theme": {"bg": "#150f02", "primary": "#fbbf24"},
    "difficulty_notes": ("Beginner: three tries per puzzle, three-digit locks.  Intermediate: two tries.  "
                         "Expert: two tries, longer password rules and four-digit locks."),
    "story": [
        "Deep beneath DIGITAL CITY lies the INFINITY VAULT, the secure archive protecting the city's "
        "most important information. A corrupted security system has locked the vault from inside, and "
        "the ancient authentication protocols are failing.",
        "You are recruited as a vault access specialist. Each chamber is protected by a different kind "
        "of security challenge: password strength tests, symbol patterns, logic locks and authentication "
        "knowledge.",
        "Work through every chamber to restore the vault's security, and learn how real passwords and "
        "logins are protected. Important: every password in this game is a fictional puzzle. Never type "
        "your real passwords into any game.",
    ],
    "characters": [
        ("VAULT RUNNER", "You: a security specialist with an access scanner, a digital key interface and a logic tool."),
        ("KEYMASTER ARIA", "An AI guide who explains security concepts and gives hints."),
        ("THE SENTINEL", "The vault's guardian program, challenging you with puzzles."),
    ],
    "objective": ("Solve each chamber's challenges: classify password strength, build a password that "
                  "meets the rules, deduce a lock code from clues, continue patterns and answer "
                  "authentication questions."),
    "controls": [
        "Mouse: click answer buttons, keypad digits and the SUBMIT button",
        "Keyboard: type your fictional password in the password-building puzzle (Backspace deletes, Enter submits)",
        "Use the HINT button (-15). ESC: pause",
    ],
    "rules": [
        "Strength classification +50.  Other correct puzzles +100.  Wrong answer -20.  Hint -15.",
        "Finish a level without any hint for +100 bonus.",
        "After too many wrong tries the answer is revealed with an explanation and you move on.",
        "A level is completed when every challenge is resolved.",
    ],
    "levels": [
        {"name": "The Entry Gate", "target_time": 150,
         "brief": "KEYMASTER ARIA: \"Welcome to the vault. First, can you tell strong passwords from weak ones?\"",
         "edu": "Strong passwords are long, varied and unpredictable. Avoid common words, sequences, repeats and years."},
        {"name": "The Symbol Chamber", "target_time": 150,
         "brief": "KEYMASTER ARIA: \"Patterns guard this door. Find the rule, then build a password with symbols.\"",
         "edu": "Spotting rules in data is logical thinking. Symbols and mixed characters make passwords harder to guess."},
        {"name": "The Logic Vault", "target_time": 200,
         "brief": "KEYMASTER ARIA: \"These locks open by deduction. Read every clue, then eliminate.\"",
         "edu": "Deduction, narrowing options with each clue, is how analysts reason. It is also why short numeric PINs are easy to crack."},
        {"name": "The Authentication Core", "target_time": 200,
         "brief": "KEYMASTER ARIA: \"The core tests what you know about logins: MFA, managers, and breaches.\"",
         "edu": "Good authentication layers protections: unique passwords, a password manager and multi-factor authentication."},
        {"name": "The Infinity Vault", "target_time": 300,
         "brief": "KEYMASTER ARIA: \"Everything you have learned, one of each. Open the Infinity Vault!\"",
         "edu": "Real security combines strong unique passwords, multi-factor authentication and awareness of scams."},
    ],
    "ending": ("The Infinity Vault swings open. Its secrets are safe again, and you know how real "
               "passwords and logins are protected. You are a Password Master."),
}

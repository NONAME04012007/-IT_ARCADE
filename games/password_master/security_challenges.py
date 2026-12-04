"""Authentication knowledge questions (educational and accurate)."""

QUESTIONS = [
    ("What does multi-factor authentication (MFA) add to a password?",
     ["A second proof of identity, such as a code or device", "A longer password", "A faster login", "A way to skip passwords"], 0,
     "MFA requires two or more different kinds of proof (something you know, have or are), so a stolen password alone is not enough."),
    ("Why is reusing the same password on many sites risky?",
     ["One breached site exposes all your accounts", "It makes passwords expire sooner", "Sites reject reused passwords", "It slows down logins"], 0,
     "Attackers try leaked passwords on other sites (credential stuffing). Use a unique password for every account."),
    ("What is the main benefit of a password manager?",
     ["It creates and stores strong unique passwords for you", "It removes the need for any security", "It shares passwords with friends", "It makes weak passwords strong"], 0,
     "A password manager lets you use long, unique, random passwords without memorising each one."),
    ("Which is generally the strongest choice?",
     ["A long passphrase of unrelated words plus numbers", "Your pet's name", "Your birthday", "The word 'password' with a 1"], 0,
     "Length and unpredictability matter most. Personal details and common words are easy to guess."),
    ("What should you do if a website tells you your password appeared in a data breach?",
     ["Change it everywhere you used it", "Ignore it", "Add one character to it", "Send it to the website's support"], 0,
     "Change the password on that site and any other site where you reused it. Support staff never need your password."),
    ("What is phishing's goal in relation to passwords?",
     ["To trick you into revealing them", "To make them stronger", "To store them safely", "To remove them"], 0,
     "Phishing impersonates trusted parties to make you hand over credentials or codes."),
    ("A text message asks you to read back a 6-digit login code. What should you do?",
     ["Never share it with anyone", "Share it with support", "Share it if the sender sounds friendly", "Post it online"], 0,
     "Verification codes are secrets. Real services never ask you to read them out."),
    ("Which statement about 'password hashing' on a server is true?",
     ["Passwords are stored as one-way hashes, not plain text", "Hashes can be reversed with a key", "Hashing makes passwords shorter for you", "Hashing is the same as encryption"], 0,
     "Servers should store only salted one-way hashes, so a database leak does not directly reveal passwords."),
    ("Which login method is usually the most resistant to phishing?",
     ["A hardware security key or passkey", "SMS codes", "Security questions", "A shorter password"], 0,
     "Security keys and passkeys are bound to the real website, so a fake site cannot capture a usable login."),
    ("Why are security questions like 'mother's maiden name' weak?",
     ["Answers can often be found or guessed", "They are too long", "They expire", "They require MFA"], 0,
     "Facts about you are often public. Treat answers like passwords, or avoid such questions."),
    ("How often should a strong, unique password be changed if there is no sign of compromise?",
     ["When there is a reason, such as a breach or suspected leak", "Every day", "Every hour", "Never, even after a breach"], 0,
     "Modern guidance favours long unique passwords changed upon evidence of compromise, not forced frequent changes."),
    ("What is a brute-force attack?",
     ["Trying many passwords automatically until one works", "Guessing your name once", "A physical break-in", "An email scam"], 0,
     "Brute force tries combinations at high speed; longer, more varied passwords greatly increase the work required."),
]


def make_question(rng, used=None):
    used = used if used is not None else set()
    pool = [i for i in range(len(QUESTIONS)) if i not in used] or list(range(len(QUESTIONS)))
    i = rng.choice(pool)
    used.add(i)
    q, opts, correct, why = QUESTIONS[i]
    tagged = [(o, k == correct) for k, o in enumerate(opts)]
    rng.shuffle(tagged)
    return dict(type="E", id=i, question=q, options=tagged, explain=why)

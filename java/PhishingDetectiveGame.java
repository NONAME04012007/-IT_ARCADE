import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public final class PhishingDetectiveGame extends QuizArcadeGame {
    public static final int CORRECT_POINTS = 100;
    public static final int CLUE_POINTS = 25;
    public static final int WRONG_PENALTY = 25;
    public static final int HINT_PENALTY = 10;
    public static final int PERFECT_BONUS = 100;
    public static final int EXPERT_SECONDS = 45;
    private static final List<Scenario> SCENARIOS = buildScenarios();
    private List<Scenario> levelScenarios;
    private int emailIndex;
    private int levelHints;
    private int levelCorrect;
    private int campaignCluesFound;
    private EmailRound round;
    private final List<Boolean> results = new ArrayList<>();

    public PhishingDetectiveGame() {
        super(GameCatalog.get("phishing_detective"));
    }

    @Override
    protected int pointsForCorrectAnswer() {
        return 125;
    }

    @Override
    protected void resetGameMode() {
        levelScenarios = SCENARIOS.stream().filter(scenario -> scenario.level() == level).toList();
        emailIndex = 0;
        levelHints = 0;
        levelCorrect = 0;
        campaignCluesFound = 0;
        results.clear();
        round = new EmailRound(levelScenarios.get(0), difficulty);
    }

    public Scenario currentEmail() {
        ensureStarted();
        return levelScenarios.get(emailIndex);
    }

    public EmailRound currentRound() {
        ensureStarted();
        return round;
    }

    public int emailIndex() { return emailIndex; }
    public int emailsInLevel() { return levelScenarios == null ? 5 : levelScenarios.size(); }
    public int levelHints() { return levelHints; }
    public int campaignCluesFound() { return campaignCluesFound; }
    public boolean levelPassed() {
        return !results.isEmpty() && results.size() == emailsInLevel()
            && levelCorrect / (double) emailsInLevel() >= 0.6;
    }
    public boolean perfectLevel() {
        return !results.isEmpty() && results.size() == emailsInLevel()
            && results.stream().allMatch(Boolean::booleanValue);
    }

    public Inspection inspect(String field) {
        ensureStarted();
        Inspection inspection = round.inspect(field);
        levelScore += inspection.points();
        if (inspection.newClue() && currentEmail().campaign()) {
            campaignCluesFound++;
        }
        return inspection;
    }

    public String hint() {
        ensureStarted();
        levelHints++;
        levelScore = Math.max(0, levelScore - HINT_PENALTY);
        return round.hint();
    }

    public Verdict classify(Boolean saysPhishing) {
        ensureStarted();
        Verdict verdict = round.classify(saysPhishing);
        levelScore = Math.max(0, levelScore + verdict.points());
        results.add(verdict.correct());
        if (verdict.correct()) {
            correctAnswers++;
            levelCorrect++;
        }
        if (results.size() == emailsInLevel()) {
            finished = true;
            questionIndex = questionCount();
            if (perfectLevel()) {
                levelScore += PERFECT_BONUS;
            }
        }
        return verdict;
    }

    public void nextEmail() {
        ensureStarted();
        if (!round.done()) {
            throw new IllegalStateException("Classify the current email before continuing.");
        }
        if (emailIndex + 1 >= emailsInLevel()) {
            throw new IllegalStateException("There are no more emails in this level.");
        }
        emailIndex++;
        questionIndex = emailIndex;
        round = new EmailRound(levelScenarios.get(emailIndex), difficulty);
    }

    public boolean tick(double seconds) {
        ensureStarted();
        if (!round.tick(seconds)) {
            return false;
        }
        classify(null);
        return true;
    }

    public record Field(String key, String label, String text) {}

    public record Scenario(String id, int level, boolean phishing, String senderName, String senderAddress,
                           String subject, List<String> paragraphs, String displayedLink, String realLink,
                           String attachment, Map<String, String> clues, Map<String, String> safeNotes,
                           String explanation, boolean campaign) {
        public Scenario {
            paragraphs = List.copyOf(paragraphs);
            clues = Collections.unmodifiableMap(new LinkedHashMap<>(clues));
            safeNotes = Collections.unmodifiableMap(new LinkedHashMap<>(safeNotes));
            if (id == null || !id.matches("[1-5][a-e]") || level < 1 || level > 5
                || !id.startsWith(Integer.toString(level)) || senderAddress == null
                || !isReservedAddress(senderAddress) || displayedLink != null && realLink == null
                || realLink != null && !isReservedAddress(realLink)
                || phishing != !clues.isEmpty()) {
                throw new IllegalArgumentException("Invalid or unsafe fictional email scenario: " + id);
            }
        }
    }

    public record Inspection(String kind, String text, int points, boolean newClue) {}

    public record Verdict(boolean correct, int points, List<String> missedClues, String explanation,
                          boolean timedOut) {
        public Verdict {
            missedClues = List.copyOf(missedClues);
        }
    }

    public static final class EmailRound {
        private final Scenario email;
        private final int difficulty;
        private final Set<String> inspected = new LinkedHashSet<>();
        private final Set<String> found = new LinkedHashSet<>();
        private final Set<String> preseeded = new LinkedHashSet<>();
        private boolean done;
        private Boolean correct;
        private double timeLeft;

        private EmailRound(Scenario email, int difficulty) {
            this.email = email;
            this.difficulty = difficulty;
            timeLeft = difficulty == 2 ? EXPERT_SECONDS : Double.POSITIVE_INFINITY;
            if (difficulty == 0 && !email.clues().isEmpty()) {
                String first = email.clues().keySet().iterator().next();
                found.add(first);
                inspected.add(first);
                preseeded.add(first);
            }
        }

        public Scenario email() { return email; }
        public boolean done() { return done; }
        public Boolean correct() { return correct; }
        public double timeLeft() { return timeLeft; }
        public Set<String> inspected() { return Set.copyOf(inspected); }
        public Set<String> found() { return Set.copyOf(found); }
        public Set<String> preseeded() { return Set.copyOf(preseeded); }
        public boolean hideAddress() { return difficulty == 2 && !inspected.contains("sender"); }

        public List<Field> fields() {
            List<Field> fields = new ArrayList<>();
            String sender = hideAddress() ? email.senderName()
                : email.senderName() + " <" + email.senderAddress() + ">";
            fields.add(new Field("sender", "FROM", sender));
            fields.add(new Field("subject", "SUBJECT", email.subject()));
            for (int i = 0; i < email.paragraphs().size(); i++) {
                fields.add(new Field("p" + (i + 1), i == 0 ? "MESSAGE" : "", email.paragraphs().get(i)));
            }
            if (email.displayedLink() != null) {
                fields.add(new Field("link", "LINK", email.displayedLink()));
            }
            if (email.attachment() != null) {
                fields.add(new Field("attach", "ATTACHMENT", email.attachment()));
            }
            return List.copyOf(fields);
        }

        public Inspection inspect(String key) {
            if (done) {
                throw new IllegalStateException("This email has already been classified.");
            }
            Field field = fields().stream().filter(row -> row.key().equals(key)).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("This email has no field named " + key));
            boolean fresh = inspected.add(key);
            String detail = "";
            if (key.equals("sender")) {
                detail = "Real address: " + email.senderAddress() + "\n";
            } else if (key.equals("link")) {
                detail = "Displayed: " + email.displayedLink() + "\nReal destination: " + email.realLink() + "\n";
            }
            if (email.clues().containsKey(key)) {
                boolean newClue = found.add(key);
                return new Inspection("clue", detail + "SUSPICIOUS: " + email.clues().get(key),
                    fresh && newClue ? CLUE_POINTS : 0, newClue && !preseeded.contains(key));
            }
            String note = email.safeNotes().getOrDefault(key,
                "This detail looks consistent with a normal message.");
            return new Inspection("fine", detail + note, 0, false);
        }

        public String hint() {
            List<String> pending = email.clues().keySet().stream().filter(key -> !found.contains(key)).toList();
            if (!pending.isEmpty()) {
                return "Look closely at the " + fieldLabel(pending.get(0)).toLowerCase()
                    + ": something does not fit.";
            }
            if (email.phishing()) {
                return "You have found the visible clues. Weigh them together.";
            }
            return "Check each part. If everything fits normal business, it may be legitimate.";
        }

        public boolean tick(double seconds) {
            if (done || difficulty != 2) {
                return false;
            }
            timeLeft = Math.max(0, timeLeft - Math.max(0, seconds));
            return timeLeft <= 0;
        }

        public Verdict classify(Boolean saysPhishing) {
            if (done) {
                throw new IllegalStateException("This email has already been classified.");
            }
            done = true;
            correct = saysPhishing != null && saysPhishing == email.phishing();
            List<String> missed = email.clues().keySet().stream().filter(key -> !found.contains(key)).toList();
            found.addAll(email.clues().keySet());
            return new Verdict(correct, correct ? CORRECT_POINTS : -WRONG_PENALTY,
                missed, email.explanation(), saysPhishing == null);
        }
    }

    private static String fieldLabel(String key) {
        return switch (key) {
            case "sender" -> "FROM";
            case "subject" -> "SUBJECT";
            case "p1", "p2" -> "MESSAGE";
            case "link" -> "LINK";
            case "attach" -> "ATTACHMENT";
            default -> "MESSAGE";
        };
    }

    private static boolean isReservedAddress(String value) {
        String domain = value;
        int at = domain.lastIndexOf('@');
        if (at >= 0) {
            domain = domain.substring(at + 1);
        } else {
            int scheme = domain.indexOf("://");
            if (scheme >= 0) {
                domain = domain.substring(scheme + 3);
            }
            int slash = domain.indexOf('/');
            if (slash >= 0) {
                domain = domain.substring(0, slash);
            }
        }
        return domain.endsWith(".example") || domain.endsWith(".test");
    }

    private static Scenario scenario(String id, boolean phishing, String senderName, String senderAddress,
                                     String subject, String p1, String p2, String displayedLink, String realLink,
                                     String attachment, String explanation, boolean campaign, String... clues) {
        Map<String, String> clueMap = new LinkedHashMap<>();
        for (int i = 0; i < clues.length; i += 2) {
            clueMap.put(clues[i], clues[i + 1]);
        }
        Map<String, String> safe = new LinkedHashMap<>();
        if (!phishing) {
            safe.put("sender", "The sender's domain matches the organisation and the sender is expected.");
            safe.put("p1", "Nothing unusual: the message asks for no secrets and fits normal business.");
        }
        return new Scenario(id, Integer.parseInt(id.substring(0, 1)), phishing, senderName, senderAddress,
            subject, List.of(p1, p2), displayedLink, realLink, attachment, clueMap, safe, explanation, campaign);
    }

    private static List<Scenario> buildScenarios() {
        return List.of(
            scenario("1a", true, "Security Team", "alert@paypa1-secure.example", "URGENT: account closes today",
                "Dear Customer, suspicious activity was detected.", "Verify your password now or lose access.",
                "Verify account", "http://paypa1-secure.example/verify", null,
                "Look-alike sender, urgency, generic greeting, and password request.", false,
                "sender", "The domain substitutes a digit for a familiar brand name.",
                "subject", "Extreme urgency pressures the reader to act.",
                "p1", "Generic greeting provides no personal context.",
                "p2", "A legitimate service should never ask for a password by email.",
                "link", "The destination is an unfamiliar unencrypted look-alike site."),
            scenario("1b", false, "Maya Santos", "maya.santos@nova-tech.example", "Team meeting moved to 3 PM",
                "Tomorrow's sprint review moves to 3 PM in Room 204.",
                "The agenda is on the shared drive as usual. Thanks, Maya.", null, null, null,
                "Expected colleague, ordinary details, and no risky request.", false),
            scenario("1c", true, "WinBig Rewards", "noreply@mega-prizes-4u.example", "You won a FREE laptop!",
                "You were selected as today's lucky winner.", "Pay a fee by entering your card details to claim it.",
                "Claim your prize", "http://mega-prizes-4u.example/claim", null,
                "Unsolicited prize plus a request for card details.", false,
                "sender", "An unknown organisation contacted you without context.",
                "subject", "An unexpected prize is too good to be true.",
                "p2", "A prize should not require card details to be released.",
                "link", "Unencrypted destination on an unfamiliar domain."),
            scenario("1d", false, "NOVA TECH Helpdesk", "helpdesk@nova-tech.example",
                "Scheduled maintenance this Saturday", "Systems will be offline Saturday from 1 to 3 AM.",
                "No action is required. Check the intranet for updates.", null, null, null,
                "Informational message that asks the reader to do nothing risky.", false),
            scenario("1e", true, "Bank Support", "support@first-bank-help.example", "Your password has expired",
                "Dear user, your password expires today.", "Reply with your password and PIN to keep access.",
                null, null, null, "A request to email a password and PIN is a clear warning sign.", false,
                "sender", "The help domain is not the bank's official fictional domain.",
                "p1", "Generic greeting and awkward grammar are suspicious.",
                "p2", "Banks never need passwords or PINs by email."),
            scenario("2a", true, "SwiftShip Delivery", "tracking@swiftship-update.example", "Parcel held: pay a fee",
                "A delivery could not be completed. Pay a small fee to release it.",
                "You did not order anything? Pay now to avoid a return.",
                "swiftship.example/track", "http://fee-pay.test/track", null,
                "Mismatched destination and an unexpected delivery fee.", false,
                "sender", "The sender uses an unrelated parcel-update domain.",
                "link", "Displayed text and actual destination do not match.",
                "p1", "Small fees are a common payment-theft pretext."),
            scenario("2b", false, "SwiftShip", "notifications@swiftship.example", "Order #48213 has shipped",
                "Your USB-C hub order #48213 shipped today.", "View tracking in your account as usual.",
                "View order", "https://swiftship.example/account", null,
                "Specific expected order and matching, secure destination.", false),
            scenario("2c", true, "Courier Notice", "deliveries@swiftship.example.parcel-help.test",
                "Delivery failed: action needed", "Open the attached label and print it.",
                "Bring it to the depot within 24 hours.", null, null, "Delivery_Label.pdf.exe",
                "Decoy sender domain and executable disguised as a PDF.", false,
                "sender", "The real domain ends in parcel-help.test.",
                "attach", "The .exe extension means this is an executable, not a PDF.",
                "p1", "An unexpected attachment should not be opened."),
            scenario("2d", false, "Campus Mail Room", "mailroom@school-admin.example",
                "Package ready for pickup", "A package addressed to you arrived.",
                "Bring your student ID to the mail room before Friday.", null, null, null,
                "A plain notice with an in-person action and no link or payment.", false),
            scenario("2e", true, "Account Desk", "service@nova-tech-access.example",
                "Storage warning: sign in today", "Your mailbox is nearly full.",
                "Sign in through the link below to avoid losing messages.",
                "Open mailbox", "http://nova-tech-access.example/login", null,
                "A look-alike login site uses a threat to harvest credentials.", false,
                "sender", "The domain adds an unapproved access suffix.",
                "subject", "The warning creates pressure.",
                "link", "The login destination is not the real company domain."),
            scenario("3a", true, "Dr. Elena Ruiz (CEO)", "elena.ruiz.ceo@gmail-mail.example",
                "Quick favor - confidential", "I am in a meeting and cannot talk.",
                "Buy five gift cards and send me the codes. Do not tell anyone.",
                null, null, null, "Executive impersonation uses secrecy, urgency, and gift-card codes.", false,
                "sender", "A company executive should use the company domain.",
                "p1", "Being unavailable discourages independent verification.",
                "p2", "Gift-card codes and secrecy are common impersonation tactics."),
            scenario("3b", false, "Elena Ruiz", "elena.ruiz@nova-tech.example", "Quarterly town hall Friday",
                "Join us Friday at 10 AM in the auditorium.",
                "Slides will be shared afterwards on the intranet.", null, null, null,
                "Company domain and an ordinary announcement with no request.", false),
            scenario("3c", true, "IT Administrator", "admin@nova-tech-support.example",
                "Mailbox full: re-login required", "Your mailbox is full. Sign in now to avoid losing messages.",
                "Use the portal link below.", "portal.nova-tech.example",
                "http://nova-tech-support.example/login", null,
                "A look-alike admin domain leads to a fake login page.", false,
                "sender", "The support suffix is not the company domain.",
                "link", "The link leads to a different unencrypted site.",
                "p1", "A threat of lost mail rushes the reader."),
            scenario("3d", false, "HR Department", "hr@nova-tech.example",
                "Update your emergency contacts", "Review your contacts in the HR portal.",
                "Type the intranet address yourself; the deadline is end of month.", null, null, null,
                "A reasonable reminder that explicitly avoids email links.", false),
            scenario("3e", true, "Benefits Office", "benefits@nova-tech-claim.example",
                "Confirm details to receive a bonus", "A new benefit is waiting for you.",
                "Reply with your employee ID and bank details to claim it.", null, null, null,
                "Sensitive financial information should not be sent in an email reply.", false,
                "sender", "The domain is an unverified look-alike.",
                "subject", "A surprise bonus is being used as bait.",
                "p2", "Never email bank details or employee credentials."),
            scenario("4a", true, "Procurement", "invoices@nova-tech.example.phantom-relay.test",
                "Invoice PHX-3391 overdue", "Please review the attached invoice and confirm payment.",
                "Ticket: PHX-3391.", null, null, "Invoice_3391.xlsm",
                "A decoy sender domain and unexpected macro-enabled spreadsheet.", true,
                "sender", "The true domain ends with phantom-relay.test.",
                "attach", "An unexpected macro-enabled workbook may run hidden code."),
            scenario("4b", false, "Finance", "finance@nova-tech.example", "Expense report approved",
                "Your expense report #771 was approved.", "Reimbursement arrives with next payroll.", null, null,
                null, "Expected report update from the company domain.", false),
            scenario("4c", true, "Support Desk", "help@nova-tech-helpdesk.phantom-relay.test",
                "Ticket PHX-4410: MFA reset", "Approve the sign-in prompt sent to your phone.",
                "Reply with the six-digit code you receive.", null, null, null,
                "Never share one-time codes; this PHX message is part of the campaign.", true,
                "sender", "The domain ends in phantom-relay.test.",
                "p2", "A verification code is a secret that must not be shared."),
            scenario("4d", true, "Maya Santos", "maya.santos@nova-tech.example", "Shared document: Q4 roadmap",
                "Maya shared a file with you.", "Open it to add your comments.",
                "Open Q4 roadmap", "https://docs.nova-tech.example.phantom-relay.test/q4", null,
                "A plausible sender can be compromised; the true link domain is suspicious.", true,
                "link", "The destination is in the phantom-relay.test domain family."),
            scenario("4e", false, "Security Awareness", "security@nova-tech.example", "Phishing tip of the month",
                "Hover over links before clicking.", "Report suspicious messages using the Report button.",
                null, null, null, "A genuine awareness message teaches safe habits and asks for nothing.", false),
            scenario("5a", true, "NOVA TECH Payroll", "payroll@nova-tech-payroll.phantom-relay.test",
                "Bonus notification PHX-5102", "You are eligible for a bonus.",
                "Confirm your bank details on the secure page.",
                "Confirm bank details", "https://secure.nova-tech-payroll.phantom-relay.test/bonus", null,
                "The repeated campaign domain harvests bank details; HTTPS does not prove trust.", true,
                "sender", "The real sender domain ends in phantom-relay.test.",
                "p1", "Payroll should not collect bank details through an email link.",
                "link", "HTTPS does not make an untrusted domain legitimate."),
            scenario("5b", false, "Alex Cruz", "alex.cruz@nova-tech.example", "Lunch Friday?",
                "A few of us are going to lunch at noon Friday.", "Want to join?", null, null, null,
                "Ordinary colleague message with no sensitive request.", false),
            scenario("5c", true, "Legal", "legal@nova-tech.example.phantom-relay.test",
                "Subpoena notice: respond immediately", "A legal notice is attached.",
                "Open it within two hours or face penalties.", null, null, "Notice.pdf.scr",
                "Threatening deadline, decoy domain, and executable attachment.", true,
                "sender", "The true domain ends in phantom-relay.test.",
                "attach", "A .scr file is executable, not a PDF.",
                "p2", "Legal threats and very short deadlines pressure readers."),
            scenario("5d", false, "Cloud Storage", "no-reply@filebox.example", "Your weekly storage summary",
                "You used 3.2 GB of 10 GB this week.", "Manage storage in account settings.",
                "Manage storage", "https://filebox.example/settings", null,
                "Routine summary with a matching destination and no pressure.", false),
            scenario("5e", true, "Support Desk", "help@phantom-relay.test", "Ticket PHX-5190 closed",
                "Your ticket was closed.", "Click to rate your experience.",
                "Rate us", "http://survey.phantom-relay.test/rate", null,
                "Unexpected PHX ticket and a link in the recurring campaign domain.", true,
                "sender", "This unrelated domain claims to represent the company's support desk.",
                "link", "The destination is in the phantom-relay.test campaign family.")
        );
    }
}

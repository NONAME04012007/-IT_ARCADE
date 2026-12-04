import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Random;
import java.util.Set;

/** Password Master puzzle generation, evaluation, and level-session state. */
public final class PasswordMasterMechanics {
    public static final int CLASSIFICATION_POINTS = 50;
    public static final int PUZZLE_POINTS = 100;
    public static final int WRONG_PENALTY = 20;
    public static final int HINT_COST = 15;
    public static final int NO_HINT_BONUS = 100;

    private static final Set<String> COMMON = Set.of("password", "123456", "qwerty", "letmein", "iloveyou",
        "admin", "welcome", "monkey", "dragon", "abc123", "football", "login", "master", "sunshine1",
        "princess", "trustno1");
    private static final List<String> SEQUENCES = List.of("abc", "bcd", "cde", "123", "234", "345", "456",
        "567", "678", "789", "qwe", "wer", "asd", "zxc");
    private static final String SYMBOLS = "!@#$%^&*()-_=+[]{};:'\",.<>?/\\|`~";
    private static final String[] PLAN = {"AAAB", "DDDB", "CCC", "EEEA", "ABCDE"};
    private static final String[][] CURATED = {
        {"password", "123456", "qwerty123", "iloveyou1", "admin2024", "letmein"},
        {"Summer2024", "Blue!Sky9", "Sunshine#7", "Orange8Tiger"},
        {"T7#kq!9Lm$2vXe", "correct-horse-battery-staple", "Mx9$vL2@qZ7!pR4w", "Rainy-Mango-Train-42"}
    };
    private static final String[][] SECURITY_QUESTIONS = {
        {"What does multi-factor authentication add to a password?", "A second proof of identity, such as a code or device",
            "A longer password", "A faster login", "A way to skip passwords",
            "MFA requires different kinds of proof, so a stolen password alone is not enough."},
        {"Why is reusing the same password on many sites risky?", "One breached site can expose all your accounts",
            "It makes passwords expire sooner", "Sites reject reused passwords", "It slows down logins",
            "Attackers try leaked passwords on other sites. Use a unique password for every account."},
        {"What is the main benefit of a password manager?", "It creates and stores strong unique passwords",
            "It removes the need for any security", "It shares passwords with friends", "It makes weak passwords strong",
            "A password manager helps you use long, unique passwords without memorising each one."},
        {"Which is generally the strongest choice?", "A long passphrase of unrelated words plus numbers",
            "Your pet's name", "Your birthday", "The word password with a 1",
            "Length and unpredictability matter; personal details and common words are easy to guess."},
        {"What should you do if a password appeared in a data breach?", "Change it on that site and anywhere it was reused",
            "Ignore it", "Add one character to it", "Send it to support",
            "Change exposed credentials and stop reusing them. Support staff never need your password."},
        {"What is phishing's goal in relation to passwords?", "To trick you into revealing them", "To make them stronger",
            "To store them safely", "To remove them", "Phishing impersonates trusted parties to steal credentials or codes."},
        {"A text asks you to read back a six-digit login code. What should you do?", "Never share it with anyone",
            "Share it with support", "Share it if the sender sounds friendly", "Post it online",
            "Verification codes are secrets. Real services never ask you to read them out."},
        {"Which statement about password hashing is true?", "Passwords are stored as one-way hashes, not plain text",
            "Hashes can be reversed with a key", "Hashing makes passwords shorter", "Hashing is the same as encryption",
            "Servers should store salted one-way hashes rather than plain-text passwords."},
        {"Which login method is usually most resistant to phishing?", "A hardware security key or passkey",
            "SMS codes", "Security questions", "A shorter password",
            "Passkeys and security keys are bound to the real website."},
        {"Why are security questions like a maiden name weak?", "Answers can often be found or guessed",
            "They are too long", "They expire", "They require MFA", "Facts about you are often public; treat answers like passwords."},
        {"When should a strong, unique password be changed?", "When there is a reason, such as a breach or suspected leak",
            "Every day", "Every hour", "Never, even after a breach",
            "Change passwords when there is evidence of compromise, not on an arbitrary frequent schedule."},
        {"What is a brute-force attack?", "Trying many passwords automatically until one works",
            "Guessing your name once", "A physical break-in", "An email scam",
            "Brute force tries combinations rapidly; length and variety increase the work required."}
    };

    private PasswordMasterMechanics() {}

    public record Strength(int length, boolean lower, boolean upper, boolean digit, boolean symbol,
                          int characterClasses, List<String> issues, int score, String label, String explanation) {
        public Strength {
            issues = List.copyOf(issues);
        }
    }

    public record Requirement(String text, boolean satisfied) {}

    public record Puzzle(char type, String prompt, List<String> choices, String answer, String explanation,
                         String hint, List<Requirement> requirements, String code, List<String> clues,
                         List<String> pattern) {
        public Puzzle {
            choices = List.copyOf(choices);
            requirements = List.copyOf(requirements);
            clues = List.copyOf(clues);
            pattern = List.copyOf(pattern);
        }
    }

    public record Turn(boolean correct, boolean resolved, int scoreDelta, String feedback, String revealedAnswer) {}

    public static int challengeCount(int level) {
        checkLevel(level);
        return PLAN[level - 1].length();
    }

    public static Strength analyze(String password) {
        String pw = password == null ? "" : password;
        String lowerPw = pw.toLowerCase(Locale.ROOT);
        boolean lower = pw.chars().anyMatch(Character::isLowerCase);
        boolean upper = pw.chars().anyMatch(Character::isUpperCase);
        boolean digit = pw.chars().anyMatch(Character::isDigit);
        boolean symbol = pw.chars().anyMatch(c -> SYMBOLS.indexOf(c) >= 0);
        List<String> issues = new ArrayList<>();
        if (COMMON.stream().anyMatch(lowerPw::contains)) {
            issues.add("contains a very common password or word");
        }
        if (SEQUENCES.stream().anyMatch(lowerPw::contains)) {
            issues.add("contains an easy keyboard or number sequence");
        }
        for (int i = 0; i + 2 < pw.length(); i++) {
            if (pw.charAt(i) == pw.charAt(i + 1) && pw.charAt(i) == pw.charAt(i + 2)) {
                issues.add("repeats the same character");
                break;
            }
        }
        if (!pw.isEmpty() && pw.chars().allMatch(Character::isDigit)) {
            issues.add("uses only digits");
        }
        for (int i = 0; i + 3 < pw.length(); i++) {
            if (pw.substring(i, i + 4).matches("(19|20)\\d\\d")) {
                issues.add("includes a guessable year");
                break;
            }
        }
        int classes = (lower ? 1 : 0) + (upper ? 1 : 0) + (digit ? 1 : 0) + (symbol ? 1 : 0);
        int score = Math.min(pw.length(), 16) * 4 + classes * 8;
        for (String issue : issues) {
            score -= switch (issue) {
                case "contains a very common password or word" -> 35;
                case "contains an easy keyboard or number sequence", "repeats the same character" -> 15;
                case "uses only digits" -> 20;
                case "includes a guessable year" -> 10;
                default -> 0;
            };
        }
        score = Math.max(0, Math.min(100, score));
        String label = score < 45 ? "Weak" : score < 75 ? "Moderate" : "Strong";
        String explanation = label.toUpperCase(Locale.ROOT) + ": " + pw.length() + " characters, " + classes
            + " of 4 character types.";
        if (!issues.isEmpty()) {
            explanation += " Problems: " + String.join("; ", issues) + ".";
        } else if (label.equals("Strong")) {
            explanation += " Long, varied and not predictable: hard to guess or crack.";
        } else {
            explanation += " Longer and more varied would make it stronger.";
        }
        return new Strength(pw.length(), lower, upper, digit, symbol, classes, issues, score, label, explanation);
    }

    public static List<Requirement> checkRequirements(String password, int level, int difficulty) {
        checkLevel(level);
        if (difficulty < 0 || difficulty > 2) {
            throw new IllegalArgumentException("Difficulty must be 0, 1, or 2.");
        }
        String pw = password == null ? "" : password;
        String low = pw.toLowerCase(Locale.ROOT);
        Strength strength = analyze(pw);
        int minLength = new int[]{8, 10, 12, 12, 14}[level - 1] + (difficulty == 2 ? 2 : 0);
        List<Requirement> out = new ArrayList<>();
        out.add(new Requirement("At least " + minLength + " characters", strength.length() >= minLength));
        out.add(new Requirement("An uppercase letter", strength.upper()));
        out.add(new Requirement("A lowercase letter", strength.lower()));
        out.add(new Requirement("A digit", strength.digit()));
        if (level >= 2) {
            out.add(new Requirement("A symbol such as ! # $ %", strength.symbol()));
        }
        out.add(new Requirement("Not a common password", COMMON.stream().noneMatch(low::contains)));
        List<String> forbidden = switch (level) {
            case 1, 2 -> List.of("vault");
            case 3, 4 -> List.of("vault", "master");
            default -> List.of("vault", "master", "infinity");
        };
        for (String word : forbidden) {
            out.add(new Requirement("Does not contain '" + word + "'", !low.contains(word)));
        }
        out.add(new Requirement("No character repeated 3 times in a row",
            !strength.issues().contains("repeats the same character")));
        return List.copyOf(out);
    }

    public static List<Puzzle> buildLevel(int level, int difficulty, long seed) {
        checkLevel(level);
        if (difficulty < 0 || difficulty > 2) {
            throw new IllegalArgumentException("Difficulty must be 0, 1, or 2.");
        }
        Random random = new Random(seed);
        List<Puzzle> puzzles = new ArrayList<>();
        Set<String> usedPasswords = new HashSet<>();
        Set<Integer> usedQuestions = new HashSet<>();
        for (char type : PLAN[level - 1].toCharArray()) {
            puzzles.add(switch (type) {
                case 'A' -> classification(random, usedPasswords);
                case 'B' -> requirementPuzzle(level, difficulty);
                case 'C' -> logicLock(random, difficulty == 2 ? 4 : 3);
                case 'D' -> pattern(random, level, difficulty);
                default -> securityQuestion(random, usedQuestions);
            });
        }
        return List.copyOf(puzzles);
    }

    private static Puzzle classification(Random random, Set<String> used) {
        String[] pool = CURATED[random.nextInt(CURATED.length)];
        String password;
        do {
            password = pool[random.nextInt(pool.length)];
        } while (!used.add(password));
        Strength result = analyze(password);
        return new Puzzle('A', "How strong is this fictional password? " + password,
            List.of("Weak", "Moderate", "Strong"), result.label(), result.explanation(),
            "Count the length and character types, then check for common words or easy sequences.",
            List.of(), "", List.of(), List.of());
    }

    private static Puzzle requirementPuzzle(int level, int difficulty) {
        List<Requirement> requirements = checkRequirements("", level, difficulty);
        return new Puzzle('B', "Create a fictional password that satisfies every rule.", List.of(),
            "satisfy all requirements", "Length, variety and avoiding common words make a password harder to guess.",
            "Start with the minimum length, add all required character types, and avoid the forbidden words.",
            requirements, "", List.of(), List.of());
    }

    private static Puzzle logicLock(Random random, int length) {
        List<int[]> possible = new ArrayList<>();
        enumerateCodes(new int[length], 0, new boolean[10], possible);
        int[] secret = possible.get(random.nextInt(possible.size()));
        List<String> facts = trueFacts(secret);
        List<String> selected = new ArrayList<>();
        List<int[]> remaining = possible;
        while (remaining.size() > 1) {
            List<String> useful = new ArrayList<>();
            for (String fact : facts) {
                long remainingCount = remaining.stream().filter(code -> matches(code, fact)).count();
                if (remainingCount > 0 && remainingCount < remaining.size() && !selected.contains(fact)) {
                    useful.add(fact);
                }
            }
            if (useful.isEmpty()) {
                break;
            }
            Collections.shuffle(useful, random);
            String clue = useful.get(0);
            selected.add(clue);
            remaining = remaining.stream().filter(code -> matches(code, clue)).toList();
        }
        if (remaining.size() != 1 || !java.util.Arrays.equals(secret, remaining.get(0))) {
            throw new IllegalStateException("Could not construct a unique logic-lock solution.");
        }
        String answer = digits(secret);
        return new Puzzle('C', "Enter the " + length + "-digit code satisfying all clues.",
            List.of(), answer, "Each clue removes possibilities; only one code satisfies all of them.",
            "Use each clue to eliminate impossible codes. The code digits are distinct.",
            List.of(), answer, selected, List.of());
    }

    private static void enumerateCodes(int[] code, int at, boolean[] used, List<int[]> out) {
        if (at == code.length) {
            out.add(code.clone());
            return;
        }
        for (int digit = 0; digit < 10; digit++) {
            if (!used[digit]) {
                code[at] = digit;
                used[digit] = true;
                enumerateCodes(code, at + 1, used, out);
                used[digit] = false;
            }
        }
    }

    private static List<String> trueFacts(int[] code) {
        List<String> facts = new ArrayList<>();
        int sum = java.util.Arrays.stream(code).sum();
        facts.add("The digits add up to " + sum + ".");
        String[] positions = {"first", "second", "third", "fourth"};
        for (int i = 0; i < code.length; i++) {
            facts.add("The " + positions[i] + " digit is " + (code[i] % 2 == 0 ? "even." : "odd."));
            facts.add("The " + positions[i] + " digit is " + (code[i] >= 5 ? "greater than 4." : "less than 5."));
            for (int j = 0; j < code.length; j++) {
                if (i != j && code[i] > code[j]) {
                    facts.add("The " + positions[i] + " digit is larger than the " + positions[j] + " digit.");
                }
            }
        }
        for (int digit = 0; digit < 10; digit++) {
            facts.add(codeContains(code, digit) ? "The code contains the digit " + digit + "."
                : "The code does not contain the digit " + digit + ".");
        }
        return facts;
    }

    private static boolean matches(int[] code, String fact) {
        if (fact.startsWith("The digits add up to ")) {
            int sum = Integer.parseInt(fact.replaceAll("\\D+", ""));
            return java.util.Arrays.stream(code).sum() == sum;
        }
        if (fact.startsWith("The code contains the digit ")) {
            return codeContains(code, Integer.parseInt(fact.replaceAll("\\D+", "")));
        }
        if (fact.startsWith("The code does not contain the digit ")) {
            return !codeContains(code, Integer.parseInt(fact.replaceAll("\\D+", "")));
        }
        String[] positions = {"first", "second", "third", "fourth"};
        for (int i = 0; i < code.length; i++) {
            String prefix = "The " + positions[i] + " digit is ";
            if (fact.startsWith(prefix)) {
                String value = fact.substring(prefix.length());
                if (value.equals("even.")) return code[i] % 2 == 0;
                if (value.equals("odd.")) return code[i] % 2 != 0;
                if (value.equals("greater than 4.")) return code[i] >= 5;
                if (value.equals("less than 5.")) return code[i] < 5;
                for (int j = 0; j < code.length; j++) {
                    if (i != j && value.equals("larger than the " + positions[j] + " digit.")) {
                        return code[i] > code[j];
                    }
                }
            }
        }
        return false;
    }

    private static boolean codeContains(int[] code, int digit) {
        for (int value : code) if (value == digit) return true;
        return false;
    }

    private static String digits(int[] code) {
        StringBuilder text = new StringBuilder();
        for (int digit : code) text.append(digit);
        return text.toString();
    }

    private static Puzzle pattern(Random random, int level, int difficulty) {
        List<String> kinds = new ArrayList<>(List.of("arith", "geom", "letters"));
        if (level >= 3 || difficulty >= 1) kinds.addAll(List.of("square", "fib"));
        if (level >= 4 || difficulty == 2) kinds.add("alt");
        String kind = kinds.get(random.nextInt(kinds.size()));
        List<String> sequence = new ArrayList<>();
        String why;
        switch (kind) {
            case "arith" -> {
                int start = 1 + random.nextInt(9), step = 2 + random.nextInt(8);
                for (int i = 0; i < 6; i++) sequence.add(Integer.toString(start + step * i));
                why = "Each number adds " + step + ".";
            }
            case "geom" -> {
                int start = 1 + random.nextInt(4), ratio = random.nextBoolean() ? 2 : 3;
                for (int i = 0; i < 6; i++) sequence.add(Integer.toString(start * (int) Math.pow(ratio, i)));
                why = "Each number is multiplied by " + ratio + ".";
            }
            case "square" -> {
                int start = 1 + random.nextInt(3);
                for (int i = 0; i < 6; i++) sequence.add(Integer.toString((start + i) * (start + i)));
                why = "These are consecutive square numbers.";
            }
            case "fib" -> {
                int first = 1 + random.nextInt(4), second = 2 + random.nextInt(5);
                sequence.add(Integer.toString(first));
                sequence.add(Integer.toString(second));
                while (sequence.size() < 6) {
                    int n = sequence.size();
                    sequence.add(Integer.toString(Integer.parseInt(sequence.get(n - 1))
                        + Integer.parseInt(sequence.get(n - 2))));
                }
                why = "Each number is the sum of the two before it.";
            }
            case "alt" -> {
                int value = 1 + random.nextInt(9), add = 2 + random.nextInt(5), subtract = 1 + random.nextInt(3);
                sequence.add(Integer.toString(value));
                for (int i = 0; i < 5; i++) {
                    value += i % 2 == 0 ? add : -subtract;
                    sequence.add(Integer.toString(value));
                }
                why = "The pattern alternates: add " + add + ", then subtract " + subtract + ".";
            }
            default -> {
                int step = 1 + random.nextInt(3), start = random.nextInt(26 - 6 * step);
                for (int i = 0; i < 6; i++) sequence.add(Character.toString((char) ('A' + start + step * i)));
                why = "Each letter moves " + step + " place(s) forward in the alphabet.";
            }
        }
        int missing = 4 + random.nextInt(2);
        String answer = sequence.get(missing);
        List<String> options = new ArrayList<>();
        while (options.size() < 3) {
            String wrong;
            if (kind.equals("letters")) {
                wrong = Character.toString((char) ('A' + random.nextInt(26)));
            } else {
                int difference = random.nextInt(9) - 4;
                if (difference == 0) difference = 5;
                int candidate = Integer.parseInt(answer) + difference;
                wrong = Integer.toString(candidate > 0 ? candidate : candidate + 9);
            }
            if (!wrong.equals(answer) && !options.contains(wrong)) options.add(wrong);
        }
        options.add(answer);
        Collections.shuffle(options, random);
        List<String> shown = new ArrayList<>(sequence.subList(0, missing));
        shown.add("?");
        String hint = switch (kind) {
            case "arith" -> "Look at the difference between neighbouring numbers.";
            case "geom" -> "Try dividing a number by the one before it.";
            case "square" -> "Think of numbers multiplied by themselves.";
            case "fib" -> "Try adding two neighbouring numbers.";
            case "alt" -> "Compare every second step: the change alternates.";
            default -> "Count how many letters each step skips.";
        };
        return new Puzzle('D', "Find the missing element: " + String.join("  ", shown), options, answer,
            why, hint, List.of(), "", List.of(), shown);
    }

    private static Puzzle securityQuestion(Random random, Set<Integer> used) {
        int index;
        do {
            index = random.nextInt(SECURITY_QUESTIONS.length);
        } while (!used.add(index));
        String[] q = SECURITY_QUESTIONS[index];
        List<String> options = new ArrayList<>(List.of(q[1], q[2], q[3], q[4]));
        Collections.shuffle(options, random);
        String answer = q[1];
        return new Puzzle('E', q[0], options, answer, q[5],
            "Eliminate choices that ask you to share secrets or weaken account protection.",
            List.of(), "", List.of(), List.of());
    }

    private static void checkLevel(int level) {
        if (level < 1 || level > 5) throw new IllegalArgumentException("Level must be between 1 and 5.");
    }

    public static final class Session {
        private final int level;
        private final int difficulty;
        private final List<Puzzle> puzzles;
        private int index;
        private int wrong;
        private int hintsHere;
        private int totalHints;
        private int score;
        private String lastPassword = "";
        private boolean resolved;

        public Session(int level, int difficulty, long seed) {
            this.level = level;
            this.difficulty = difficulty;
            this.puzzles = buildLevel(level, difficulty, seed);
        }

        public int level() { return level; }
        public int index() { return index; }
        public int score() { return score; }
        public int totalHints() { return totalHints; }
        public boolean resolved() { return resolved; }
        public boolean finished() { return index >= puzzles.size(); }
        public Puzzle currentPuzzle() {
            if (finished()) throw new IllegalStateException("The level is complete.");
            return puzzles.get(index);
        }
        public int triesRemaining() { return maxWrong() - wrong; }

        public Turn submit(String answer) {
            if (finished() || resolved) throw new IllegalStateException("Resolve the current puzzle first.");
            Puzzle puzzle = currentPuzzle();
            boolean correct;
            String supplied = answer == null ? "" : answer;
            if (puzzle.type() == 'B') {
                lastPassword = supplied;
                List<Requirement> current = checkRequirements(supplied, level, difficulty);
                correct = current.stream().allMatch(Requirement::satisfied);
                if (!correct) {
                    String missing = current.stream().filter(r -> !r.satisfied()).map(Requirement::text)
                        .reduce((a, b) -> a + "; " + b).orElse("");
                    supplied = "Not yet: " + missing;
                }
            } else {
                correct = puzzle.answer().equalsIgnoreCase(supplied.trim());
            }
            int delta = 0;
            String reveal = "";
            if (correct) {
                delta = puzzle.type() == 'A' ? CLASSIFICATION_POINTS : PUZZLE_POINTS;
                score += delta;
                resolved = true;
            } else {
                wrong++;
                if (wrong >= maxWrong()) {
                    delta = puzzle.type() == 'A' ? 0 : -WRONG_PENALTY;
                    score = Math.max(0, score + delta);
                    reveal = puzzle.answer();
                    resolved = true;
                } else {
                    delta = -WRONG_PENALTY;
                    score = Math.max(0, score + delta);
                }
            }
            return new Turn(correct, resolved, delta,
                correct ? "Correct. " + puzzle.explanation()
                    : supplied.startsWith("Not yet:") ? supplied : "Not correct. Try again.",
                reveal);
        }

        public String hint() {
            if (finished() || resolved) throw new IllegalStateException("No active puzzle.");
            Puzzle puzzle = currentPuzzle();
            totalHints++;
            hintsHere++;
            score = Math.max(0, score - HINT_COST);
            if (puzzle.type() == 'B') {
                List<Requirement> missing = checkRequirements(lastPassword, level, difficulty).stream()
                    .filter(r -> !r.satisfied()).toList();
                return "Still missing: " + (missing.isEmpty() ? "all requirements are met" : missing.get(0).text());
            }
            if (puzzle.type() == 'C') {
                int digit = Math.min(hintsHere - 1, puzzle.code().length() - 1);
                return "Digit " + (digit + 1) + " of the code is " + puzzle.code().charAt(digit) + ".";
            }
            if (puzzle.type() == 'E') {
                return "It is NOT: " + puzzle.choices().stream().filter(c -> !c.equals(puzzle.answer())).findFirst().orElse("");
            }
            return puzzle.hint();
        }

        public int advance() {
            if (!resolved) throw new IllegalStateException("Resolve the current puzzle first.");
            index++;
            wrong = 0;
            hintsHere = 0;
            resolved = false;
            return index;
        }

        public int completeBonus() {
            if (!finished()) throw new IllegalStateException("Finish every puzzle first.");
            return totalHints == 0 ? NO_HINT_BONUS : 0;
        }

        private int maxWrong() {
            return currentPuzzle().type() == 'A' ? 1 : difficulty == 0 ? 3 : 2;
        }
    }
}

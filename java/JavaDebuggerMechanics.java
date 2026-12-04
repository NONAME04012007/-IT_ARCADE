import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Pattern;

/** Source-editing challenges and a bounded, non-executing Java fix validator. */
public final class JavaDebuggerMechanics {
    private static final int[] GIVE_UP_AFTER = {3, 3, 5};
    private static final int[] ATTEMPT_POINTS = {100, 75, 50};
    private static final Set<String> KEYWORDS = Set.of("public", "private", "protected", "static", "void", "class",
        "int", "double", "boolean", "String", "return", "if", "else", "for", "while", "new", "true", "false",
        "null", "final", "char", "long", "short", "byte");
    private static final List<List<Challenge>> LEVELS = createChallenges();

    private JavaDebuggerMechanics() {}

    public record Token(String text, String kind) {}

    public record Challenge(String id, String title, String task, String code, String solution, String expected,
                            List<String> hints, String explanation, List<String> required, List<String> banned) {
        public Challenge {
            hints = List.copyOf(hints);
            required = List.copyOf(required);
            banned = List.copyOf(banned);
        }
    }

    public record RunResult(boolean passed, boolean resolved, int attempt, int pointsAwarded,
                            String status, String message, String output) {}

    public static int challengeCount(int level) {
        checkLevel(level);
        return LEVELS.get(level - 1).size();
    }

    public static List<Challenge> challengesFor(int level) {
        checkLevel(level);
        return LEVELS.get(level - 1);
    }

    public static List<Token> tokenize(String line) {
        List<Token> tokens = new ArrayList<>();
        int i = 0;
        while (i < line.length()) {
            int start = i;
            char c = line.charAt(i);
            if (c == '/' && i + 1 < line.length() && line.charAt(i + 1) == '/') {
                tokens.add(new Token(line.substring(i), "comment"));
                break;
            }
            if (c == '"') {
                i++;
                while (i < line.length()) {
                    if (line.charAt(i) == '\\' && i + 1 < line.length()) {
                        i += 2;
                    } else if (line.charAt(i++) == '"') {
                        break;
                    }
                }
                tokens.add(new Token(line.substring(start, i), "string"));
            } else if (Character.isDigit(c)) {
                i++;
                while (i < line.length() && (Character.isDigit(line.charAt(i)) || line.charAt(i) == '.')) i++;
                tokens.add(new Token(line.substring(start, i), "number"));
            } else if (Character.isLetter(c) || c == '_') {
                i++;
                while (i < line.length() && (Character.isLetterOrDigit(line.charAt(i)) || line.charAt(i) == '_')) i++;
                String word = line.substring(start, i);
                tokens.add(new Token(word, KEYWORDS.contains(word) ? "keyword" : "word"));
            } else {
                i++;
                while (i < line.length() && Character.isWhitespace(line.charAt(i))) i++;
                tokens.add(new Token(line.substring(start, i), "other"));
            }
        }
        return List.copyOf(tokens);
    }

    public static final class EditorBuffer {
        public static final int MAX_LINES = 40;
        public static final int MAX_LINE_LENGTH = 90;
        private final List<String> lines = new ArrayList<>();
        private int row;
        private int column;

        public EditorBuffer(String text) {
            setText(text);
        }

        public void setText(String text) {
            lines.clear();
            String trimmed = text == null ? "" : text.replaceFirst("\n+$", "");
            String[] split = trimmed.split("\n", -1);
            java.util.Collections.addAll(lines, split);
            if (lines.isEmpty()) lines.add("");
            row = 0;
            column = 0;
        }

        public String text() {
            return String.join("\n", lines) + "\n";
        }

        public List<String> lines() {
            return List.copyOf(lines);
        }

        public int row() { return row; }
        public int column() { return column; }

        public void placeCursor(int newRow, int newColumn) {
            row = Math.max(0, Math.min(lines.size() - 1, newRow));
            column = Math.max(0, Math.min(lines.get(row).length(), newColumn));
        }

        public void insert(String value) {
            String line = lines.get(row);
            if (line.length() + value.length() > MAX_LINE_LENGTH) return;
            lines.set(row, line.substring(0, column) + value + line.substring(column));
            column += value.length();
        }

        public void newline() {
            if (lines.size() >= MAX_LINES) return;
            String line = lines.get(row);
            String head = line.substring(0, column);
            String tail = line.substring(column);
            String indent = line.substring(0, line.length() - line.stripLeading().length());
            if (head.stripTrailing().endsWith("{")) indent += "    ";
            lines.set(row, head);
            lines.add(row + 1, indent + tail);
            row++;
            column = indent.length();
        }

        public void backspace() {
            if (column > 0) {
                String line = lines.get(row);
                lines.set(row, line.substring(0, column - 1) + line.substring(column));
                column--;
            } else if (row > 0) {
                column = lines.get(row - 1).length();
                lines.set(row - 1, lines.get(row - 1) + lines.remove(row));
                row--;
            }
        }

        public void delete() {
            String line = lines.get(row);
            if (column < line.length()) {
                lines.set(row, line.substring(0, column) + line.substring(column + 1));
            } else if (row + 1 < lines.size()) {
                lines.set(row, line + lines.remove(row + 1));
            }
        }

        public boolean key(String key) {
            switch (key.toLowerCase(Locale.ROOT)) {
                case "backspace" -> backspace();
                case "delete" -> delete();
                case "enter" -> newline();
                case "tab" -> insert("    ");
                case "home" -> column = 0;
                case "end" -> column = lines.get(row).length();
                case "left arrow" -> moveHorizontal(-1);
                case "right arrow" -> moveHorizontal(1);
                case "up arrow" -> moveVertical(-1);
                case "down arrow" -> moveVertical(1);
                default -> { return false; }
            }
            return true;
        }

        private void moveHorizontal(int direction) {
            column += direction;
            if (column < 0 && row > 0) {
                row--;
                column = lines.get(row).length();
            } else if (column < 0) {
                column = 0;
            } else if (column > lines.get(row).length() && row + 1 < lines.size()) {
                row++;
                column = 0;
            } else {
                column = Math.min(column, lines.get(row).length());
            }
        }

        private void moveVertical(int direction) {
            row = Math.max(0, Math.min(lines.size() - 1, row + direction));
            column = Math.min(column, lines.get(row).length());
        }
    }

    public static final class Session {
        private final int level;
        private final int difficulty;
        private final List<Challenge> challenges;
        private final EditorBuffer editor;
        private int index;
        private int attempts;
        private int hintsHere;
        private int totalHints;
        private int score;
        private boolean resolved;
        private boolean gaveUp;

        public Session(int level, int difficulty) {
            checkLevel(level);
            if (difficulty < 0 || difficulty > 2) throw new IllegalArgumentException("Difficulty must be 0, 1, or 2.");
            this.level = level;
            this.difficulty = difficulty;
            this.challenges = challengesFor(level);
            this.editor = new EditorBuffer(challenges.get(0).code());
        }

        public int level() { return level; }
        public int index() { return index; }
        public int attempts() { return attempts; }
        public int hintsUsed() { return hintsHere; }
        public int score() { return score; }
        public boolean resolved() { return resolved; }
        public boolean gaveUp() { return gaveUp; }
        public boolean finished() { return index >= challenges.size(); }
        public EditorBuffer editor() { return editor; }

        public Challenge currentChallenge() {
            if (finished()) throw new IllegalStateException("The level is complete.");
            return challenges.get(index);
        }

        public String hint() {
            ensureEditable();
            List<String> hints = currentChallenge().hints();
            int hintIndex = Math.min(hintsHere, hints.size() - 1);
            String hint = hints.get(hintIndex);
            if (difficulty == 2 && hintIndex == hints.size() - 1) {
                hint = hints.get(Math.max(0, hintIndex - 1)) + " (No more help on Expert.)";
            }
            hintsHere++;
            totalHints++;
            return hint;
        }

        public RunResult run() {
            ensureEditable();
            Challenge challenge = currentChallenge();
            List<String> missing = challenge.required().stream()
                .filter(expression -> !Pattern.compile(expression).matcher(editor.text()).find()).toList();
            List<String> forbidden = challenge.banned().stream()
                .filter(expression -> Pattern.compile(expression).matcher(editor.text()).find()).toList();
            attempts++;
            if (missing.isEmpty() && forbidden.isEmpty()) {
                int award = hintsHere > 0 ? 25 : ATTEMPT_POINTS[Math.min(attempts, 3) - 1];
                score += award;
                resolved = true;
                return new RunResult(true, true, attempts, award, "passed",
                    "The source contains the expected fix. The game never executes player code.",
                    challenge.expected());
            }
            String issue = !missing.isEmpty() ? "Expected fix not found: " + missing.get(0)
                : "The buggy expression is still present: " + forbidden.get(0);
            return new RunResult(false, false, attempts, 0, "needs_fix", issue, "");
        }

        public boolean canGiveUp() {
            return !finished() && !resolved && attempts >= GIVE_UP_AFTER[difficulty];
        }

        public String giveUp() {
            ensureEditable();
            if (!canGiveUp()) throw new IllegalStateException("Run the code more times before revealing the fix.");
            gaveUp = true;
            resolved = true;
            return currentChallenge().solution();
        }

        public int advance() {
            if (!resolved) throw new IllegalStateException("Fix or reveal the current challenge first.");
            index++;
            attempts = 0;
            hintsHere = 0;
            resolved = false;
            if (!finished()) editor.setText(currentChallenge().code());
            return index;
        }

        public int completionBonus() {
            if (!finished()) throw new IllegalStateException("Finish every challenge first.");
            return totalHints == 0 && !gaveUp ? 100 : 0;
        }

        private void ensureEditable() {
            if (finished() || resolved) throw new IllegalStateException("There is no active challenge.");
        }
    }

    private static List<List<Challenge>> createChallenges() {
        List<List<Challenge>> levels = new ArrayList<>();
        levels.add(List.of(
            c("l1_semicolon", "Missing semicolon", "Print Hello, Java!",
                "System.out.println(\"Hello, Java!\")", "System.out.println(\"Hello, Java!\");", "Hello, Java!\n",
                "println\\(\"Hello, Java!\"\\)\\s*;", ""),
            c("l1_string", "Unclosed string", "Print Debugging is fun",
                "System.out.println(\"Debugging is fun);", "System.out.println(\"Debugging is fun\");",
                "Debugging is fun\n", "\"Debugging is fun\"\\s*\\)\\s*;", ""),
            c("l1_case", "Wrong capitalisation", "Print Welcome",
                "system.out.println(\"Welcome\");", "System.out.println(\"Welcome\");", "Welcome\n",
                "\\bSystem\\.out\\.println", "\\bsystem\\.out"),
            c("l1_brace", "Missing brace", "Close the loop before printing Loop done",
                "for (int i = 0; i < 2; i++) {\n    int x = i;\nSystem.out.println(\"Loop done\");",
                "for (int i = 0; i < 2; i++) {\n    int x = i;\n}\nSystem.out.println(\"Loop done\");",
                "Loop done\n", "int x = i;\\s*\\}", ""),
            c("l1_type", "Wrong keyword", "Print the text stored in message",
                "string message = \"Ready\";\nSystem.out.println(message);",
                "String message = \"Ready\";\nSystem.out.println(message);", "Ready\n",
                "\\bString message", "\\bstring message")));
        levels.add(List.of(
            c("l2_offbyone", "Off by one", "Print numbers 1 to 5",
                "for (int i = 1; i < 5; i++) { System.out.println(i); }",
                "for (int i = 1; i <= 5; i++) { System.out.println(i); }", "1\n2\n3\n4\n5\n",
                "i\\s*<=\\s*5", "i\\s*<\\s*5\\b"),
            c("l2_assign", "Assignment instead of comparison", "Print Even for even numbers, otherwise Odd",
                "if (n % 2 = 0) { System.out.println(\"Even\"); }",
                "if (n % 2 == 0) { System.out.println(\"Even\"); }", "Odd\n",
                "%\\s*2\\s*==\\s*0", ""),
            c("l2_intdiv", "Integer division", "Print the average of 7 and 8 as 7.5",
                "double avg = (a + b) / 2;", "double avg = (a + b) / 2.0;", "7.5\n",
                "/\\s*2\\.0|\\(double\\)", ""),
            c("l2_sum", "Wrong accumulator", "Print the sum of 1 through 4",
                "sum = i;", "sum += i;", "10\n", "sum\\s*\\+=\\s*i|sum\\s*=\\s*sum\\s*\\+\\s*i", ""),
            c("l2_condition", "Wrong condition", "A score of 50 or more passes",
                "if (score > 50) { System.out.println(\"Pass\"); }",
                "if (score >= 50) { System.out.println(\"Pass\"); }", "Pass\n", "score\\s*>=\\s*50", "")));
        levels.add(List.of(
            c("l3_types", "Type mismatch", "Store 42 in an int and print it",
                "int answer = \"42\";", "int answer = 42;", "42\n", "int answer\\s*=\\s*42\\s*;", ""),
            c("l3_uninit", "Uninitialised variable", "Print the total of 3 and 4",
                "int total; int a = 3; int b = 4; System.out.println(total);",
                "int total; int a = 3; int b = 4; total = a + b; System.out.println(total);",
                "7\n", "total\\s*=\\s*a\\s*\\+\\s*b", ""),
            c("l3_scope", "Variable out of scope", "Print 9 computed inside the if block",
                "if (true) { int value = 9; } System.out.println(value);",
                "int value = 0; if (true) { value = 9; } System.out.println(value);",
                "9\n", "int value\\s*=\\s*0\\s*;\\s*if", ""),
            c("l3_strcmp", "Comparing Strings", "Compare two strings by their text",
                "if (a == b) { System.out.println(\"Match\"); }",
                "if (a.equals(b)) { System.out.println(\"Match\"); }", "Match\n", "a\\.equals\\(b\\)", "a\\s*==\\s*b"),
            c("l3_concat", "Concatenation", "Print Total: 12 from 5 and 7",
                "System.out.println(\"Total: \" + x + y);",
                "System.out.println(\"Total: \" + (x + y));", "Total: 12\n", "\\(\\s*x\\s*\\+\\s*y\\s*\\)", "")));
        levels.add(List.of(
            c("l4_array", "Array out of bounds", "Print the final value in a three-element array",
                "System.out.println(data[3]);", "System.out.println(data[data.length - 1]);", "30\n",
                "data\\[\\s*(2|data\\.length\\s*-\\s*1)\\s*\\]", "data\\[\\s*3\\s*\\]"),
            c("l4_return", "Missing return", "Return the square from the method",
                "static int square(int n) { int result = n * n; }",
                "static int square(int n) { int result = n * n; return result; }", "49\n",
                "return\\s+(result|n\\s*\\*\\s*n)\\s*;", ""),
            c("l4_args", "Argument order", "Subtract 7 from 10",
                "subtract(7, 10)", "subtract(10, 7)", "3\n", "subtract\\(\\s*10\\s*,\\s*7\\s*\\)", ""),
            c("l4_loopsum", "Array loop", "Sum every element in an array",
                "for (int i = 0; i <= nums.length; i++) { sum += nums[i]; }",
                "for (int i = 0; i < nums.length; i++) { sum += nums[i]; }", "60\n",
                "i\\s*<\\s*nums\\.length", "<=\\s*nums\\.length"),
            c("l4_static", "Static call", "Call twice from the static main method",
                "int twice(int n) { return n * 2; }", "static int twice(int n) { return n * 2; }",
                "8\n", "static\\s+int\\s+twice", "")));
        levels.add(List.of(
            c("l5_grades", "Grade calculator", "Calculate a decimal average and grade",
                "double avg = total / scores.length;", "double avg = (double) total / scores.length;",
                "Average: 82.5\nGrade: B\n",
                "\\(double\\)\\s*total|total\\s*/\\s*\\(double\\)|total\\s*\\*\\s*1\\.0", ""),
            c("l5_final", "Final Boss: Word Counter", "Count words longer than three letters",
                "for (int i = 0; i <= words.length; i++) { if (isLong(words[i]) { count++; } }\n"
                    + "System.out.println(\"Long words: \" + count)",
                "for (int i = 0; i < words.length; i++) { if (isLong(words[i])) { count++; } }\n"
                    + "System.out.println(\"Long words: \" + count);",
                "Long words: 3\n", "isLong\\(words\\[i\\]\\)\\)|count\\)\\s*;|i\\s*<\\s*words\\.length",
                "<=\\s*words\\.length")));
        return levels.stream().map(List::copyOf).toList();
    }

    private static Challenge c(String id, String title, String task, String buggy, String fixed,
                               String expected, String required, String banned) {
        String header = "public class Main {\n    public static void main(String[] args) {\n";
        String footer = "\n    }\n}";
        String code = header + indent(buggy) + footer;
        String solution = header + indent(fixed) + footer;
        return new Challenge(id, title, task, code, solution, expected,
            List.of("Inspect the compiler or output and locate the first problem.",
                "Check the relevant Java syntax or boundary condition.", "Apply the small fix and run the challenge again."),
            "Debug one issue at a time, then verify the program's expected behavior.",
            List.of(required), banned.isEmpty() ? List.of() : List.of(banned));
    }

    private static String indent(String text) {
        return "        " + text.replace("\n", "\n        ");
    }

    private static void checkLevel(int level) {
        if (level < 1 || level > 5) throw new IllegalArgumentException("Level must be between 1 and 5.");
    }
}

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;

public final class WordRainEngine {
    public enum WordClass {
        SHORT, MEDIUM, LONG
    }

    public record FallingWord(int id, String text, double x, double y, WordClass wordClass) {}

    public record TypeResult(boolean accepted, boolean completed, boolean won, int points,
                             String feedback) {}

    private static final double TOP = 0.33;
    private static final double FLOOR = -0.26;
    private static final double[] SPEED_BASE = {0.070, 0.090, 0.110};
    private static final double[] SPEED_PER_LEVEL = {0.010, 0.012, 0.013};
    private static final double[] SPAWN_INTERVAL = {4.0, 3.2, 2.5};
    private static final int[] MAX_ACTIVE = {2, 3, 4};
    private static final int[] TARGET_BASE = {8, 10, 12, 14, 16};
    private static final int[][] CLASS_WEIGHTS = {{80, 20, 0}, {15, 70, 15}, {0, 35, 65}};
    private static final List<List<String>> WORDS = List.of(
        List.of("mouse", "screen", "laptop", "file", "folder", "click", "cursor", "icon",
            "email", "data", "drive", "cloud", "power", "menu", "save", "copy", "paste",
            "tablet", "digital", "keyboard", "monitor", "computer", "internet", "desktop",
            "printer", "software", "hardware", "download", "browser", "website", "storage",
            "technology", "information", "application", "Operating System", "Web Browser",
            "Search Engine", "Desktop Icon", "Computer Mouse", "File Explorer", "Programming"),
        List.of("RAM", "SSD", "GPU", "CPU", "mouse", "fan", "chip", "port", "cable", "disk",
            "USB", "HDMI", "BIOS", "ROM", "cache", "board", "keyboard", "monitor", "processor",
            "speaker", "webcam", "battery", "graphics", "storage", "scanner", "printer",
            "circuit", "heatsink", "firmware", "capacitor", "resistor", "bluetooth",
            "motherboard", "Power Supply", "Hard Drive", "Graphics Card", "Solid State Drive",
            "Cooling Fan", "Memory Module", "Expansion Slot", "Optical Drive", "Touch Screen"),
        List.of("Linux", "Python", "loop", "Java", "code", "bug", "array", "class", "byte",
            "debug", "syntax", "string", "float", "input", "output", "stack", "queue", "Git",
            "Windows", "compiler", "variable", "function", "database", "algorithm", "interface",
            "program", "boolean", "integer", "library", "recursion", "debugger", "iterator",
            "terminal", "framework", "compile", "application", "programming", "Operating System",
            "Source Code", "Object Oriented", "Version Control", "Machine Code", "Data Structure"),
        List.of("router", "server", "VPN", "LAN", "WAN", "DNS", "HTTP", "HTTPS", "port", "hash",
            "virus", "spam", "token", "WiFi", "proxy", "ping", "trojan", "worm", "patch",
            "cipher", "Ethernet", "protocol", "firewall", "malware", "phishing", "password",
            "bandwidth", "spyware", "antivirus", "gateway", "latency", "backdoor", "botnet",
            "spoofing", "encryption", "authentication", "vulnerability", "ransomware",
            "IP Address", "Firewall Rule", "Network Switch", "Two Factor", "Brute Force",
            "Social Engineering", "Denial of Service"),
        List.of("kernel", "cache", "heap", "API", "SQL", "JSON", "XML", "regex", "thread",
            "mutex", "hash", "proxy", "query", "schema", "shell", "SSH", "TCP", "UDP",
            "algorithm", "virtual", "container", "cluster", "encrypt", "latency", "firmware",
            "protocol", "database", "compiler", "scalable", "parallel", "pipeline", "bandwidth",
            "hypervisor", "kubernetes", "virtualization", "Cloud Computing", "Machine Learning",
            "Load Balancer", "Version Control", "Operating System", "Data Encryption",
            "Penetration Test", "Zero Day Exploit", "Distributed System", "Authentication",
            "Vulnerability", "Cybersecurity", "Infrastructure")
    );

    private final int level;
    private final int difficulty;
    private final int targetCount;
    private final int maxActive;
    private final int livesAtStart;
    private final Random random;
    private final List<WordState> active = new ArrayList<>();
    private final Set<String> recent = new HashSet<>();
    private final List<String> recentOrder = new ArrayList<>();
    private int nextId = 1;
    private int lives;
    private int score;
    private int completed;
    private int missed;
    private int keysTotal;
    private int keysCorrect;
    private int completedCharacters;
    private double elapsedSeconds;
    private double spawnTimer = 0.5;
    private String buffer = "";
    private Integer lockedWordId;
    private boolean finished;
    private boolean won;

    public WordRainEngine(int level, int difficulty) {
        if (level < 1 || level > 5 || difficulty < 0 || difficulty > 2) {
            throw new IllegalArgumentException("Invalid Word Rain level or difficulty.");
        }
        this.level = level;
        this.difficulty = difficulty;
        targetCount = Math.max(1, (int) Math.round(TARGET_BASE[level - 1]
            * new double[]{1.0, 1.25, 1.5}[difficulty]));
        maxActive = MAX_ACTIVE[difficulty] + (level - 1) / 2;
        livesAtStart = new int[]{5, 4, 3}[difficulty];
        lives = livesAtStart;
        random = new Random();
    }

    public List<FallingWord> activeWords() {
        return active.stream()
            .map(word -> new FallingWord(word.id, word.text, word.x, word.y, word.wordClass))
            .toList();
    }

    public String buffer() {
        return buffer;
    }

    public int targetCount() {
        return targetCount;
    }

    public int completed() {
        return completed;
    }

    public int missed() {
        return missed;
    }

    public int lives() {
        return lives;
    }

    public int score() {
        return score;
    }

    public int keysWrong() {
        return keysTotal - keysCorrect;
    }

    public double accuracy() {
        return keysTotal == 0 ? 100.0 : keysCorrect * 100.0 / keysTotal;
    }

    public double wordsPerMinute() {
        return elapsedSeconds <= 0 ? 0
            : (completedCharacters / 5.0) / (elapsedSeconds / 60.0);
    }

    public boolean finished() {
        return finished;
    }

    public boolean won() {
        return won;
    }

    public void tick(double seconds) {
        if (finished || seconds <= 0) {
            return;
        }
        double dt = Math.min(seconds, 0.1);
        elapsedSeconds += dt;
        double speed = currentSpeed();
        for (WordState word : List.copyOf(active)) {
            word.y -= speed * dt;
            if (word.y <= FLOOR) {
                active.remove(word);
                missed++;
                lives = Math.max(0, lives - 1);
                retarget();
                if (lives == 0) {
                    finished = true;
                    return;
                }
            }
        }
        spawnTimer -= dt;
        if (active.isEmpty()) {
            spawnTimer = Math.min(spawnTimer, 0.3);
        }
        while (spawnTimer <= 0 && active.size() < maxActive
            && completed + active.size() < targetCount) {
            spawnWord();
            spawnTimer += Math.max(1.4, SPAWN_INTERVAL[difficulty] - 0.25 * (level - 1));
        }
    }

    public TypeResult typeChar(char input) {
        if (finished || Character.isISOControl(input)) {
            return new TypeResult(false, false, won, 0, "");
        }
        char ch = Character.toLowerCase(input);
        if (ch == ' ' && buffer.isEmpty()) {
            return new TypeResult(false, false, won, 0, "");
        }
        keysTotal++;
        String candidate = buffer + ch;
        List<WordState> matches = matching(candidate);
        if (matches.isEmpty()) {
            return new TypeResult(false, false, false, 0, "No word matches that letter.");
        }
        keysCorrect++;
        WordState exact = matches.stream()
            .filter(word -> word.key.equals(candidate))
            .findFirst().orElse(null);
        if (exact != null) {
            return complete(exact);
        }
        buffer = candidate;
        if (lockedWordId == null || active.stream().noneMatch(word -> word.id == lockedWordId)
            || active.stream().filter(word -> word.id == lockedWordId)
                .noneMatch(word -> word.key.startsWith(candidate))) {
            lockedWordId = matches.get(0).id;
        }
        return new TypeResult(true, false, false, 0, "Keep typing.");
    }

    public void backspace() {
        if (finished || buffer.isEmpty()) {
            return;
        }
        buffer = buffer.substring(0, buffer.length() - 1);
        if (buffer.isEmpty()) {
            lockedWordId = null;
        } else {
            List<WordState> matches = matching(buffer);
            if (lockedWordId == null || matches.stream().noneMatch(w -> w.id == lockedWordId)) {
                lockedWordId = matches.isEmpty() ? null : matches.get(0).id;
            }
        }
    }

    public void forceLoss() {
        if (!finished) {
            lives = 0;
            finished = true;
            won = false;
        }
    }

    public int completionBonus() {
        if (!won) {
            return 0;
        }
        return lives * 50 + (keysTotal > 0 && accuracy() >= 95.0 ? 100 : 0);
    }

    private double currentSpeed() {
        double progress = Math.min(1.0, completed / (double) targetCount);
        double base = SPEED_BASE[difficulty] + SPEED_PER_LEVEL[difficulty] * (level - 1);
        return base * (1.0 + 0.15 * progress);
    }

    private TypeResult complete(WordState word) {
        if (!active.remove(word)) {
            return new TypeResult(false, false, false, 0, "");
        }
        double remaining = Math.max(0, Math.min(1, (word.y - FLOOR) / (TOP - FLOOR)));
        int letters = word.text.replace(" ", "").length();
        int classBonus = word.wordClass == WordClass.SHORT ? 0
            : word.wordClass == WordClass.MEDIUM ? 20 : 40;
        int multiplier = new int[]{100, 125, 150}[difficulty];
        int base = (letters * 10 + classBonus) * multiplier / 100;
        int points = base + (int) Math.round(base * 0.5 * remaining);
        score += points;
        completed++;
        completedCharacters += word.text.length();
        buffer = "";
        lockedWordId = null;
        if (completed >= targetCount) {
            finished = true;
            won = true;
            score += completionBonus();
        }
        return new TypeResult(true, true, won, points, " +" + points);
    }

    private void spawnWord() {
        List<String> pool = WORDS.get(level - 1);
        List<String> available = pool.stream()
            .filter(text -> active.stream().noneMatch(word -> word.key.equals(text.toLowerCase())))
            .filter(text -> !recent.contains(text.toLowerCase()))
            .toList();
        List<String> candidates = available.isEmpty()
            ? pool.stream()
                .filter(text -> active.stream().noneMatch(word -> word.key.equals(text.toLowerCase())))
                .toList()
            : available;
        if (candidates.isEmpty()) {
            candidates = pool;
        }
        int[] weights = CLASS_WEIGHTS[difficulty];
        int roll = random.nextInt(100);
        WordClass selectedClass = roll < weights[0] ? WordClass.SHORT
            : roll < weights[0] + weights[1] ? WordClass.MEDIUM : WordClass.LONG;
        List<String> selected = candidates.stream()
            .filter(text -> wordClass(text) == selectedClass).toList();
        String text = (selected.isEmpty() ? candidates : selected)
            .get(random.nextInt((selected.isEmpty() ? candidates : selected).size()));
        double halfWidth = Math.min(0.62, text.length() * 0.007 + 0.02);
        double x = -0.8 + halfWidth
            + random.nextDouble() * Math.max(0.01, 1.6 - 2 * halfWidth);
        active.add(new WordState(nextId++, text, x, TOP, wordClass(text)));
        if (recentOrder.size() == 12) {
            recent.remove(recentOrder.remove(0));
        }
        String key = text.toLowerCase();
        recent.add(key);
        recentOrder.add(key);
    }

    private List<WordState> matching(String prefix) {
        return active.stream().filter(word -> word.key.startsWith(prefix))
            .sorted(Comparator.comparingDouble(word -> word.y)).toList();
    }

    private void retarget() {
        if (buffer.isEmpty()) {
            lockedWordId = null;
            return;
        }
        List<WordState> matches = matching(buffer);
        if (matches.isEmpty()) {
            buffer = "";
            lockedWordId = null;
        } else if (lockedWordId == null || matches.stream().noneMatch(word -> word.id == lockedWordId)) {
            lockedWordId = matches.get(0).id;
        }
    }

    private static WordClass wordClass(String text) {
        int length = text.length();
        return length <= 6 ? WordClass.SHORT : length <= 9 ? WordClass.MEDIUM : WordClass.LONG;
    }

    private static final class WordState {
        private final int id;
        private final String text;
        private final String key;
        private final WordClass wordClass;
        private final double x;
        private double y;

        private WordState(int id, String text, double x, double y, WordClass wordClass) {
            this.id = id;
            this.text = text;
            this.key = text.toLowerCase();
            this.x = x;
            this.y = y;
            this.wordClass = wordClass;
        }
    }
}

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Properties;
import java.util.Objects;
import java.util.function.Consumer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public final class PlayerProgress {
    private final Path file;
    private final Properties data = new Properties();
    private final String username;
    private final String deviceId;
    private final Consumer<Path> savedCallback;

    public PlayerProgress(Path directory, String username) throws IOException {
        this(directory, username, "local", ignored -> {});
    }

    public PlayerProgress(Path directory, String username, Consumer<Path> savedCallback)
            throws IOException {
        this(directory, username, "local", savedCallback);
    }

    public PlayerProgress(Path directory, String username, String deviceId,
                          Consumer<Path> savedCallback) throws IOException {
        this.username = username;
        if (deviceId == null || !deviceId.matches("[A-Za-z0-9_-]{1,64}")) {
            throw new IllegalArgumentException("Invalid installation identifier.");
        }
        this.deviceId = deviceId;
        this.savedCallback = Objects.requireNonNull(savedCallback, "savedCallback");
        Files.createDirectories(directory);
        file = directory.resolve("arcade-progress.properties");
        boolean importLegacy = !Files.exists(file);
        if (Files.exists(file)) {
            try (InputStream input = Files.newInputStream(file)) {
                data.load(input);
            }
        }
        if (data.getProperty("player.name") == null) {
            data.setProperty("player.name", importLegacy ? legacyName(directory, username) : username);
        }
        if (importLegacy) {
            importLegacyProgress(directory);
            save();
        }
    }

    public String name() {
        return data.getProperty("player.name", username);
    }

    public void rename(String name) throws IOException {
        if (name == null || !name.strip().matches("[A-Za-z0-9 _-]{1,16}")) {
            throw new IllegalArgumentException("Use 1-16 letters, numbers, spaces, underscores, or hyphens.");
        }
        data.setProperty("player.name", name.strip());
        save();
    }

    public int score() {
        int total = 0;
        for (GameDefinition game : GameCatalog.all()) {
            for (int level = 1; level <= 5; level++) {
                total += bestScore(game.id(), level);
            }
        }
        return total;
    }

    public int bestScore(String gameId, int level) {
        return integer(gameId + ".best." + level, 0);
    }

    public int unlockedLevel(String gameId) {
        return Math.max(1, Math.min(5, integer(gameId + ".unlocked", 1)));
    }

    public int difficulty() {
        return Math.max(0, Math.min(2, integer("difficulty", 0)));
    }

    public void setDifficulty(int difficulty) throws IOException {
        if (difficulty < 0 || difficulty > 2) {
            throw new IllegalArgumentException("Difficulty must be 0, 1, or 2.");
        }
        data.setProperty("difficulty", Integer.toString(difficulty));
        save();
    }

    public int completedLevels(String gameId) {
        int count = 0;
        for (int level = 1; level <= 5; level++) {
            if (Boolean.parseBoolean(data.getProperty(gameId + ".completed." + level, "false"))) {
                count++;
            }
        }
        return count;
    }

    public long attempts(String gameId) {
        GameCatalog.get(gameId);
        String prefix = gameId + ".attempts.";
        long total = Math.max(0, longValue(gameId + ".attempts"));
        for (String key : data.stringPropertyNames()) {
            if (key.startsWith(prefix)) {
                total = addSaturated(total, Math.max(0, longValue(key)));
            }
        }
        return total;
    }

    public long totalAttempts() {
        return GameCatalog.all().stream().mapToLong(game -> attempts(game.id()))
            .reduce(0, PlayerProgress::addSaturated);
    }

    public void recordAttempt(String gameId) throws IOException {
        GameCatalog.get(gameId);
        String key = gameId + ".attempts." + deviceId;
        long current = Math.max(0, longValue(key));
        if (current < Long.MAX_VALUE) {
            data.setProperty(key, Long.toString(current + 1));
            save();
        }
    }

    public int completedGameCount() {
        int count = 0;
        for (GameDefinition game : GameCatalog.all()) {
            if (completedLevels(game.id()) == 5) {
                count++;
            }
        }
        return count;
    }

    public void recordLevel(String gameId, int level, int score) throws IOException {
        GameCatalog.get(gameId);
        if (level < 1 || level > 5 || score < 0) {
            throw new IllegalArgumentException("Invalid level result.");
        }
        String key = gameId + ".best." + level;
        data.setProperty(key, Integer.toString(Math.max(score, bestScore(gameId, level))));
        data.setProperty(gameId + ".completed." + level, "true");
        if (level < 5 && level >= unlockedLevel(gameId)) {
            data.setProperty(gameId + ".unlocked", Integer.toString(level + 1));
        }
        save();
    }

    private int integer(String key, int fallback) {
        try {
            return Integer.parseInt(data.getProperty(key, Integer.toString(fallback)));
        } catch (NumberFormatException ignored) {
            return fallback;
        }
    }

    private long longValue(String key) {
        try {
            return Long.parseLong(data.getProperty(key, "0"));
        } catch (NumberFormatException ignored) {
            return 0;
        }
    }

    private static long addSaturated(long left, long right) {
        if (Long.MAX_VALUE - left < right) {
            return Long.MAX_VALUE;
        }
        return left + right;
    }

    private String legacyName(Path directory, String fallback) throws IOException {
        String json = readLegacyFile(directory.resolve("player_profile.json"));
        Matcher match = Pattern.compile("\"name\"\\s*:\\s*\"((?:\\\\.|[^\"\\\\])*)\"").matcher(json);
        if (!match.find()) {
            return fallback;
        }
        String name = match.group(1).replace("\\\"", "\"").replace("\\\\", "\\");
        return name.isBlank() ? fallback : name.substring(0, Math.min(16, name.length()));
    }

    private void importLegacyProgress(Path directory) throws IOException {
        String profileJson = readLegacyFile(directory.resolve("player_profile.json"));
        String scoresJson = readLegacyFile(directory.resolve("high_scores.json"));
        for (GameDefinition game : GameCatalog.all()) {
            Matcher gameScores = Pattern.compile("\"" + Pattern.quote(game.id())
                + "\"\\s*:\\s*\\{([^}]*)\\}").matcher(scoresJson);
            if (gameScores.find()) {
                Matcher score = Pattern.compile("\"([1-5])\"\\s*:\\s*(\\d+)")
                    .matcher(gameScores.group(1));
                while (score.find()) {
                    int level = Integer.parseInt(score.group(1));
                    data.setProperty(game.id() + ".best." + level, score.group(2));
                }
            }
            Matcher completed = Pattern.compile("\"" + Pattern.quote(game.id())
                + "\"\\s*:\\s*\\[([^]]*)\\]").matcher(profileJson);
            if (completed.find()) {
                Matcher level = Pattern.compile("\\b([1-5])\\b").matcher(completed.group(1));
                while (level.find()) {
                    data.setProperty(game.id() + ".completed." + level.group(1), "true");
                }
            }
            Matcher unlockedSection = Pattern.compile("\"unlocked_levels\"\\s*:\\s*\\{([^}]*)\\}")
                .matcher(profileJson);
            if (unlockedSection.find()) {
                Matcher unlocked = Pattern.compile("\"" + Pattern.quote(game.id())
                    + "\"\\s*:\\s*([1-5])").matcher(unlockedSection.group(1));
                if (unlocked.find()) {
                    data.setProperty(game.id() + ".unlocked", unlocked.group(1));
                }
            }
            Matcher difficultySection = Pattern.compile("\"difficulty\"\\s*:\\s*\\{([^}]*)\\}")
                .matcher(profileJson);
            if (difficultySection.find()) {
                Matcher difficulty = Pattern.compile("\"" + Pattern.quote(game.id())
                    + "\"\\s*:\\s*([0-2])").matcher(difficultySection.group(1));
                if (difficulty.find()) {
                    data.setProperty(game.id() + ".difficulty", difficulty.group(1));
                    data.putIfAbsent("difficulty", difficulty.group(1));
                }
            }
        }
    }

    private String readLegacyFile(Path path) throws IOException {
        if (!Files.isRegularFile(path)) {
            return "";
        }
        return Files.readString(path);
    }

    private void save() throws IOException {
        Path temporary = Files.createTempFile(file.getParent(), "progress-", ".tmp");
        try {
            try (OutputStream output = Files.newOutputStream(temporary)) {
                data.store(output, "IT ARCADE player progress");
            }
            try {
                Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException error) {
                Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(temporary);
        }
        savedCallback.accept(file);
    }
}

public abstract class ArcadeGame {
    public record AnswerResult(boolean correct, boolean levelComplete, String explanation,
                               int questionNumber, int pointsAwarded) {}

    public record GameResult(boolean passed, int score, int correct, int total,
                             int livesRemaining, String lesson) {}

    protected final GameDefinition definition;
    protected int level;
    protected int difficulty;
    protected int levelScore;
    protected int correctAnswers;
    protected int questionIndex;
    protected int lives;
    protected int score;
    protected boolean finished;
    protected double elapsedSeconds;

    protected ArcadeGame(GameDefinition definition) {
        this.definition = definition;
    }

    public final GameDefinition definition() {
        return definition;
    }

    public final int level() {
        return level;
    }

    public final int difficulty() {
        return difficulty;
    }

    public final int lives() {
        return lives;
    }

    public final int levelScore() {
        return levelScore;
    }

    public final int correctAnswers() {
        return correctAnswers;
    }

    public final int questionIndex() {
        return questionIndex;
    }

    public int questionCount() {
        return 5;
    }

    public final boolean finished() {
        return finished;
    }

    public final double elapsedSeconds() {
        return elapsedSeconds;
    }

    public final void startLevel(int level, int difficulty) {
        if (level < 1 || level > definition.levels().size()) {
            throw new IllegalArgumentException("Level must be between 1 and 5.");
        }
        if (difficulty < 0 || difficulty > 2) {
            throw new IllegalArgumentException("Difficulty must be 0, 1, or 2.");
        }
        this.level = level;
        this.difficulty = difficulty;
        levelScore = 0;
        correctAnswers = 0;
        questionIndex = 0;
        lives = difficulty == 2 ? 3 : difficulty == 1 ? 4 : 5;
        score = 0;
        finished = false;
        elapsedSeconds = 0;
        resetGameMode();
    }

    public final boolean advanceTime(double seconds) {
        if (finished || level < 1) {
            return finished;
        }
        elapsedSeconds += Math.max(0, seconds);
        if (elapsedSeconds >= levelInfo().targetSeconds()) {
            finished = true;
            lives = 0;
            questionIndex = questionCount();
        }
        return finished;
    }

    public final GameDefinition.LevelInfo levelInfo() {
        ensureStarted();
        return definition.levels().get(level - 1);
    }

    public abstract AnswerResult submit(String answer);

    protected abstract void resetGameMode();

    protected final AnswerResult recordAnswer(boolean correct, String explanation, int points) {
        ensureStarted();
        if (finished || questionIndex >= questionCount()) {
            throw new IllegalStateException("This level has already ended.");
        }
        int awarded = correct ? points : -Math.min(25, levelScore);
        if (correct) {
            correctAnswers++;
            levelScore += points;
        } else {
            levelScore = Math.max(0, levelScore - 25);
        }
        questionIndex++;
        if (questionIndex == questionCount()) {
            finished = true;
            if (correctAnswers >= 3) {
                levelScore += 50 * lives;
            }
        }
        return new AnswerResult(correct, finished, explanation, questionIndex, awarded);
    }

    public GameResult result() {
        ensureStarted();
        if (!finished) {
            throw new IllegalStateException("Finish the level before requesting results.");
        }
        boolean passed = correctAnswers >= 3 && lives > 0;
        return new GameResult(passed, levelScore, correctAnswers, questionCount(), lives,
            levelInfo().lesson());
    }

    protected final void ensureStarted() {
        if (level < 1) {
            throw new IllegalStateException("Start a level first.");
        }
    }
}

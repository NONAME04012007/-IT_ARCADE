import java.util.List;

public final class ItWordRainGame extends ArcadeGame {
    private WordRainEngine rain;

    public ItWordRainGame() {
        super(GameCatalog.get("it_word_rain"));
    }

    @Override
    public int questionCount() {
        return rain == null ? 5 : rain.targetCount();
    }

    public List<WordRainEngine.FallingWord> activeWords() {
        ensureStarted();
        return rain.activeWords();
    }

    public String typedPrefix() {
        ensureStarted();
        return rain.buffer();
    }

    public int completedWords() {
        ensureStarted();
        return rain.completed();
    }

    public int missedWords() {
        ensureStarted();
        return rain.missed();
    }

    public int keysWrong() {
        ensureStarted();
        return rain.keysWrong();
    }

    public double typingAccuracy() {
        ensureStarted();
        return rain.accuracy();
    }

    public double wordsPerMinute() {
        ensureStarted();
        return rain.wordsPerMinute();
    }

    public WordRainEngine.TypeResult typeChar(char input) {
        ensureStarted();
        WordRainEngine.TypeResult result = rain.typeChar(input);
        syncState();
        return result;
    }

    public void backspace() {
        ensureStarted();
        rain.backspace();
    }

    public void tickRain(double seconds) {
        ensureStarted();
        if (finished && !rain.finished()) {
            rain.forceLoss();
        } else {
            rain.tick(seconds);
        }
        syncState();
    }

    @Override
    public AnswerResult submit(String answer) {
        ensureStarted();
        if (answer == null || answer.isEmpty()) {
            return new AnswerResult(false, finished, "Type the falling IT terms.", questionIndex, 0);
        }
        int before = rain.completed();
        int points = 0;
        for (char ch : answer.toCharArray()) {
            WordRainEngine.TypeResult result = typeChar(ch);
            points += result.points();
            if (finished) {
                break;
            }
        }
        boolean completed = rain.completed() > before;
        return new AnswerResult(completed, finished,
            completed ? "Word captured." : "Keep typing a matching falling word.",
            questionIndex, points);
    }

    @Override
    public GameResult result() {
        ensureStarted();
        if (!finished) {
            throw new IllegalStateException("Finish the typing level before requesting results.");
        }
        return new GameResult(rain.won() && lives > 0, levelScore, rain.completed(),
            rain.targetCount(), lives, levelInfo().lesson());
    }

    @Override
    protected void resetGameMode() {
        rain = new WordRainEngine(level, difficulty);
        syncState();
    }

    private void syncState() {
        if (rain == null) {
            return;
        }
        levelScore = rain.score();
        lives = rain.lives();
        correctAnswers = rain.completed();
        questionIndex = rain.completed();
        if (rain.finished()) {
            finished = true;
            questionIndex = questionCount();
        }
    }
}

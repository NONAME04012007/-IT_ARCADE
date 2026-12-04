public final class JavaDebuggerGame extends QuizArcadeGame {
    private JavaDebuggerMechanics.Session mechanics;

    public JavaDebuggerGame() {
        super(GameCatalog.get("java_debugger"));
    }

    @Override
    public int questionCount() {
        return level() < 1 ? 5 : JavaDebuggerMechanics.challengeCount(level());
    }

    @Override
    protected void resetGameMode() {
        mechanics = new JavaDebuggerMechanics.Session(level, difficulty);
    }

    public JavaDebuggerMechanics.Session mechanics() {
        ensureStarted();
        return mechanics;
    }

    @Override
    public GameResult result() {
        if (level() != 5) {
            return super.result();
        }
        ensureStarted();
        if (!finished()) {
            throw new IllegalStateException("Finish the level before requesting results.");
        }
        return new GameResult(correctAnswers >= 2 && lives > 0, levelScore, correctAnswers,
            questionCount(), lives, levelInfo().lesson());
    }
}

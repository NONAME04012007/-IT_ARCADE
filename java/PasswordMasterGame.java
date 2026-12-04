public final class PasswordMasterGame extends QuizArcadeGame {
    private PasswordMasterMechanics.Session mechanics;

    public PasswordMasterGame() {
        super(GameCatalog.get("password_master"));
    }

    @Override
    public int questionCount() {
        return level() < 1 ? 5 : PasswordMasterMechanics.challengeCount(level());
    }

    @Override
    protected void resetGameMode() {
        mechanics = new PasswordMasterMechanics.Session(level, difficulty,
            level * 977L + difficulty * 31L);
    }

    public PasswordMasterMechanics.Session mechanics() {
        ensureStarted();
        return mechanics;
    }

    @Override
    protected int pointsForCorrectAnswer() {
        return 110;
    }
}

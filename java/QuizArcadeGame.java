import java.util.List;

public abstract class QuizArcadeGame extends ArcadeGame {
    protected QuizArcadeGame(GameDefinition definition) {
        super(definition);
    }

    public final GameDefinition.Challenge currentChallenge() {
        ensureStarted();
        if (definition.questions().isEmpty() || questionIndex >= questionCount()) {
            throw new IllegalStateException("There is no active challenge.");
        }
        int index = (level - 1 + questionIndex) % definition.questions().size();
        return definition.questions().get(index);
    }

    @Override
    public final AnswerResult submit(String answer) {
        int selected;
        try {
            selected = Integer.parseInt(answer);
        } catch (NumberFormatException error) {
            return recordAnswer(false, "Choose one of the displayed answers.", 0);
        }
        GameDefinition.Challenge challenge = currentChallenge();
        List<String> choices = challenge.choices();
        boolean correct = selected >= 0 && selected < choices.size()
            && selected == challenge.correctChoice();
        String explanation = challenge.explanation();
        return recordAnswer(correct, explanation, pointsForCorrectAnswer());
    }

    protected int pointsForCorrectAnswer() {
        return 100;
    }

    @Override
    protected void resetGameMode() {}
}

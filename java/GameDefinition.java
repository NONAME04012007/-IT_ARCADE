import java.util.List;

public record GameDefinition(
    String id,
    int number,
    String title,
    String subtitle,
    String category,
    String accent,
    String story,
    String objective,
    String controls,
    String rules,
    String ending,
    List<LevelInfo> levels,
    List<Challenge> questions,
    List<String> typingWords,
    Mode mode
) {
    public enum Mode {
        QUIZ,
        TYPING,
        RUNNER
    }

    public record LevelInfo(String name, String briefing, String lesson, int targetSeconds) {
        public LevelInfo {
            if (name == null || briefing == null || lesson == null || targetSeconds < 1) {
                throw new IllegalArgumentException("Invalid level information.");
            }
        }
    }

    public record Challenge(String prompt, List<String> choices, int correctChoice, String explanation) {
        public Challenge {
            choices = List.copyOf(choices);
            if (prompt == null || explanation == null || choices.size() < 2
                || correctChoice < 0 || correctChoice >= choices.size()) {
                throw new IllegalArgumentException("Invalid challenge.");
            }
        }
    }

    public GameDefinition {
        levels = List.copyOf(levels);
        questions = List.copyOf(questions);
        typingWords = List.copyOf(typingWords);
        if (levels.size() != 5) {
            throw new IllegalArgumentException("Each arcade game must have five levels.");
        }
        if (mode == Mode.QUIZ && questions.isEmpty()) {
            throw new IllegalArgumentException("Quiz games need at least one challenge.");
        }
        if (mode == Mode.TYPING && typingWords.size() < 5) {
            throw new IllegalArgumentException("Typing games need at least five words.");
        }
    }
}

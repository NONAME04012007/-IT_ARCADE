import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class PortedGameMechanicsTests {
    @Test
    void passwordAnalysisAndLevelPlansRetainTheOriginalPuzzleTypes() {
        assertEquals("Weak", PasswordMasterMechanics.analyze("password").label());
        assertTrue(PasswordMasterMechanics.analyze("Summer2024").issues().contains("includes a guessable year"));
        assertEquals(List.of(4, 4, 3, 4, 5),
            java.util.stream.IntStream.rangeClosed(1, 5)
                .map(PasswordMasterMechanics::challengeCount).boxed().toList());
        assertTrue(PasswordMasterMechanics.checkRequirements("Tulip#Garden7", 2, 1)
            .stream().allMatch(PasswordMasterMechanics.Requirement::satisfied));
        for (int seed = 0; seed < 8; seed++) {
            for (int level = 1; level <= 5; level++) {
                assertEquals(PasswordMasterMechanics.challengeCount(level),
                    PasswordMasterMechanics.buildLevel(level, seed % 3, seed).size());
            }
        }
    }

    @Test
    void passwordSessionTracksAttemptsHintsAndCompletionBonus() {
        PasswordMasterMechanics.Session session = new PasswordMasterMechanics.Session(1, 1, 17);
        assertEquals('A', session.currentPuzzle().type());
        assertTrue(session.submit("not the answer").resolved());
        session.advance();
        while (session.currentPuzzle().type() != 'B') {
            assertTrue(session.submit(session.currentPuzzle().answer()).correct());
            session.advance();
        }
        session.hint();
        assertEquals(1, session.totalHints());
        assertFalse(session.submit("bad").resolved());
        assertTrue(session.submit("Tulip8Garden").correct());
        session.advance();
        while (!session.finished()) {
            PasswordMasterMechanics.Puzzle puzzle = session.currentPuzzle();
            assertTrue(session.submit(puzzle.answer()).correct());
            session.advance();
        }
        assertEquals(0, session.completeBonus());
    }

    @Test
    void passwordModelRemainsUsableThroughTheArcadeQuizApi() {
        ArcadeGame game = new PasswordMasterGame();
        game.startLevel(1, 0);
        assertInstanceOf(QuizArcadeGame.class, game);
        assertEquals(4, game.questionCount());
        for (int i = 0; i < game.questionCount(); i++) {
            QuizArcadeGame quiz = (QuizArcadeGame) game;
            game.submit(Integer.toString(quiz.currentChallenge().correctChoice()));
        }
        assertTrue(game.result().passed());
    }

    @Test
    void debuggerIncludesTheOriginalLevelCountsAndEditorBehavior() {
        assertEquals(List.of(5, 5, 5, 5, 2),
            java.util.stream.IntStream.rangeClosed(1, 5)
                .map(JavaDebuggerMechanics::challengeCount).boxed().toList());
        JavaDebuggerMechanics.EditorBuffer editor = new JavaDebuggerMechanics.EditorBuffer("if (ready) {");
        editor.placeCursor(0, editor.lines().get(0).length());
        editor.key("enter");
        assertEquals("    ", editor.lines().get(1));
        editor.insert("return;");
        assertTrue(editor.text().contains("    return;"));
        assertEquals("keyword", JavaDebuggerMechanics.tokenize("String value = 2;").get(0).kind());
    }

    @Test
    void debuggerModelRemainsUsableThroughTheArcadeQuizApi() {
        ArcadeGame game = new JavaDebuggerGame();
        game.startLevel(5, 0);
        assertInstanceOf(QuizArcadeGame.class, game);
        assertEquals(2, game.questionCount());
        for (int i = 0; i < game.questionCount(); i++) {
            QuizArcadeGame quiz = (QuizArcadeGame) game;
            game.submit(Integer.toString(quiz.currentChallenge().correctChoice()));
        }
        assertTrue(game.result().passed());
    }

    @Test
    void debuggerSolutionsPassAndBuggyVersionsFailWithoutExecutingCode() {
        for (int level = 1; level <= 5; level++) {
            JavaDebuggerMechanics.Session session = new JavaDebuggerMechanics.Session(level, 0);
            for (JavaDebuggerMechanics.Challenge challenge : JavaDebuggerMechanics.challengesFor(level)) {
                assertEquals(challenge.id(), session.currentChallenge().id());
                assertFalse(session.run().passed(), challenge.id());
                session.editor().setText(challenge.solution());
                assertTrue(session.run().passed(), challenge.id());
                assertTrue(session.score() > 0);
                session.advance();
            }
        }
    }

    @Test
    void debuggerRunPolicyGatesRevealAndRewardsAttemptQuality() {
        JavaDebuggerMechanics.Session session = new JavaDebuggerMechanics.Session(1, 0);
        assertFalse(session.canGiveUp());
        session.hint();
        assertEquals("Missing semicolon", session.currentChallenge().title());
        for (int i = 0; i < 3; i++) session.run();
        assertTrue(session.canGiveUp());
        assertTrue(session.giveUp().contains("println"));
        JavaDebuggerMechanics.Session hinted = new JavaDebuggerMechanics.Session(1, 0);
        hinted.hint();
        hinted.editor().setText(hinted.currentChallenge().solution());
        assertEquals(25, hinted.run().pointsAwarded());
    }
}

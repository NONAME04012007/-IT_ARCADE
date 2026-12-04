import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class ArcadeJavaTests {
    @TempDir
    Path tempDirectory;

    @Test
    void catalogAndFactoryContainNineFiveLevelGames() {
        assertEquals(9, GameCatalog.all().size());
        List<ArcadeGame> games = GameFactory.createAll();
        assertEquals(9, games.size());
        for (ArcadeGame game : games) {
            assertEquals(5, game.definition().levels().size());
        }
    }

    @Test
    void quizGameCompletesAndScoresThroughItsBaseType() {
        ArcadeGame game = GameFactory.create("bug_hunter");
        game.startLevel(1, 0);

        assertInstanceOf(BugHunterGame.class, game);
        for (int i = 0; i < game.questionCount(); i++) {
            QuizArcadeGame quiz = (QuizArcadeGame) game;
            int correct = quiz.currentChallenge().correctChoice();
            ArcadeGame.AnswerResult answer = game.submit(Integer.toString(correct));
            assertTrue(answer.correct());
        }

        assertTrue(game.result().passed());
        assertEquals(5, game.result().correct());
    }

    @Test
    void wordRainFallsTypesScoresAndCompletesItsTarget() {
        ItWordRainGame game = new ItWordRainGame();
        game.startLevel(1, 0);
        for (int i = 0; i < 10 && game.activeWords().isEmpty(); i++) {
            game.tickRain(0.1);
        }
        assertFalse(game.activeWords().isEmpty());
        int initialTarget = game.questionCount();

        WordRainEngine.FallingWord first = game.activeWords().get(0);
        assertFalse(game.typeChar('!').accepted());
        assertEquals(first.text(), game.activeWords().get(0).text());

        while (!game.finished()) {
            if (game.activeWords().isEmpty()) {
                game.tickRain(0.1);
                continue;
            }
            String word = game.activeWords().get(0).text();
            for (char character : word.toCharArray()) {
                game.typeChar(character);
            }
        }

        assertEquals(initialTarget, game.completedWords());
        assertTrue(game.result().passed());
        assertEquals(initialTarget, game.result().total());
    }

    @Test
    void runnerCanFinishIts3dCourse() {
        CodeRunnerGame game = new CodeRunnerGame();
        game.startLevel(1, 0);
        for (int i = 0; i < 80 && !game.finished(); i++) {
            game.step(0.1, 1, i % 4 == 0);
        }

        assertTrue(game.finished());
        assertTrue(game.result().passed());
        assertEquals(100.0, game.progress());
    }

    @Test
    void runnerJumpUsesVerticalPhysicsAndHazardsConsumeLives() {
        CodeRunnerGame game = new CodeRunnerGame();
        game.startLevel(1, 0);

        game.step(0.02, 0, true);
        assertTrue(game.height() > 0);
        game.step(0.02, 0, false);

        for (int i = 0; i < 12; i++) {
            game.step(0.1, 1, false);
        }
        assertEquals(4, game.lives());
    }

    @Test
    void playerProgressPersistsAndImportsLegacyJson(@TempDir Path directory) throws Exception {
        Files.writeString(directory.resolve("player_profile.json"),
            "{\"name\":\"ADA\",\"completed_levels\":{\"bug_hunter\":[1]},"
                + "\"unlocked_levels\":{\"bug_hunter\":2},\"difficulty\":{\"bug_hunter\":1}}");
        Files.writeString(directory.resolve("high_scores.json"),
            "{\"levels\":{\"bug_hunter\":{\"1\":150}}}");

        PlayerProgress imported = new PlayerProgress(directory, "PLAYER");
        assertEquals("ADA", imported.name());
        assertEquals(2, imported.unlockedLevel("bug_hunter"));
        assertEquals(1, imported.difficulty());
        assertEquals(150, imported.bestScore("bug_hunter", 1));
        assertEquals(1, imported.completedLevels("bug_hunter"));

        imported.recordAttempt("bug_hunter");
        imported.recordLevel("bug_hunter", 2, 220);
        PlayerProgress reopened = new PlayerProgress(directory, "PLAYER");
        assertEquals(370, reopened.score());
        assertEquals(2, reopened.completedLevels("bug_hunter"));
        assertEquals(1, reopened.attempts("bug_hunter"));
        assertEquals(1, reopened.totalAttempts());
    }

    @Test
    void levelAttemptsAccumulatePerInstallation(@TempDir Path directory) throws Exception {
        PlayerProgress firstDevice = new PlayerProgress(directory, "ADA", "device_a", ignored -> {});
        firstDevice.recordAttempt("bug_hunter");
        firstDevice.recordAttempt("bug_hunter");

        PlayerProgress secondDevice = new PlayerProgress(directory, "ADA", "device_b", ignored -> {});
        secondDevice.recordAttempt("bug_hunter");

        PlayerProgress reopened = new PlayerProgress(directory, "ADA");
        assertEquals(3, reopened.attempts("bug_hunter"));
    }

    @Test
    void javaAccountServiceRequiresCredentialsAndActiveAccountForChanges() throws Exception {
        PlayerAccountService.AccountService accounts =
            new PlayerAccountService.AccountService(tempDirectory);
        String legacyId = accounts.activeId();
        String id = accounts.register("ada_player", "passphrase");

        assertNull(accounts.login("ada_player", "incorrect"));
        assertEquals(legacyId, accounts.activeId());
        assertEquals(id, accounts.login("ada_player", "passphrase"));
        assertThrows(IllegalArgumentException.class,
            () -> accounts.update(legacyId, "renamed_player", ""));

        accounts.update(id, "ada_lovelace", "new-passphrase");
        assertNull(accounts.authenticate("ada_player", "passphrase"));
        assertEquals(id, accounts.authenticate("ada_lovelace", "new-passphrase"));
        accounts.logout();
        assertNull(accounts.activeId());
    }
}

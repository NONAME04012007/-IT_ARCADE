import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.nio.file.Path;
import java.util.Map;
import java.util.Random;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class ThreeGamePortTests {
    @TempDir
    Path tempDirectory;

    @Test
    void bugHunterTracksQuotasFragmentsTerminalsAndReactor() {
        BugHunterGame game = new BugHunterGame();
        game.startLevel(5, 1);
        BugHunterGame.Mission mission = game.mission();

        assertEquals(15, mission.spec().quota().values().stream().mapToInt(Integer::intValue).sum());
        assertTrue(mission.spec().quota().containsKey(mission.chooseSpawn(Map.of(), new Random(2))));
        assertEquals(40, mission.capture("elite", null).pointsAwarded());
        mission.collectFragment();
        for (int i = mission.fragmentsDropped(); i < mission.spec().fragments(); i++) {
            mission.capture("hopper", null);
            mission.collectFragment();
        }
        for (String type : mission.spec().quota().keySet()) {
            for (int count = 0; count < mission.spec().quota().get(type); count++) {
                mission.capture(type, null);
            }
        }
        assertTrue(mission.quotaDone());
        assertTrue(mission.fragmentsDone());
        assertTrue(mission.reactorPhase());
        assertFalse(mission.complete());
        assertFalse(mission.updateReactor(true, 2.5));
        assertTrue(mission.updateReactor(true, 0.5));
        assertTrue(mission.complete());
        assertFalse(mission.updateReactor(false, 1));
        assertEquals(2.0, mission.reactorTime());

        game.startLevel(2, 1);
        BugHunterGame.Mission terminalMission = game.mission();
        assertTrue(terminalMission.capture("basic", 0).events().contains("terminal_progress"));
        assertTrue(terminalMission.capture("basic", 0).events().contains("terminal_restored"));
    }

    @Test
    void bugHunterNetHasReachGeometryAndCooldown() {
        BugHunterGame game = new BugHunterGame();
        game.startLevel(1, 0);
        assertFalse(game.netHits(0, 0, 0, 0, 2, 0.2, 0));
        assertTrue(game.triggerNet());
        assertFalse(game.triggerNet());
        game.advanceNet(0.14);
        assertTrue(game.netHits(0, 0, 0, 0, 2, 0.2, 0));
        assertFalse(game.netHits(0, 0, 0, 0, -2, 0.2, 0));
        assertFalse(game.netHits(0, 0, 0, 0, 2, 0.2, 3));
        game.advanceNet(0.35);
        assertEquals(BugHunterGame.NetState.Phase.IDLE, game.net().phase());
        assertFalse(game.triggerNet());
        game.advanceNet(0.55);
        assertTrue(game.triggerNet());
    }

    @Test
    void bugHunterNetUsesPitchForThreeDimensionalAim() {
        BugHunterGame game = new BugHunterGame();
        game.startLevel(1, 0);
        assertTrue(game.triggerNet());
        game.advanceNet(0.14);

        double targetZ = 2.5;
        double targetHeight = 2.0;
        double pitch = Math.toDegrees(Math.atan2(targetHeight - 0.9, targetZ));
        assertTrue(game.netHits(0, 0, 0, pitch, 0.9, 0, targetZ, 0.2, targetHeight));
        assertFalse(game.netHits(0, 0, 0, 0, 0.9, 0, targetZ, 0.2, targetHeight));
        assertFalse(game.netHits(0, 0, 0, pitch, 0.9, 0, 6, 0.2, targetHeight));
    }

    @Test
    void bugHunterSettingsPersistAndValidateCameraOptions() throws Exception {
        Path file = tempDirectory.resolve("bug-hunter-settings.properties");
        BugHunterSettings settings = new BugHunterSettings();
        settings.setHorizontalSensitivity(0.65);
        settings.setVerticalSensitivity(0.4);
        settings.setTppDistance(280);
        settings.setCameraSmoothing(12);
        settings.setFppHeight(55);
        settings.setDefaultCameraMode(BugHunter3DScene.CameraMode.FPP);
        settings.save(file);

        BugHunterSettings loaded = BugHunterSettings.load(file);
        assertEquals(0.65, loaded.horizontalSensitivity());
        assertEquals(0.4, loaded.verticalSensitivity());
        assertEquals(280, loaded.tppDistance());
        assertEquals(12, loaded.cameraSmoothing());
        assertEquals(55, loaded.fppHeight());
        assertEquals(BugHunter3DScene.CameraMode.FPP, loaded.defaultCameraMode());
        assertThrows(IllegalArgumentException.class, () -> loaded.setHorizontalSensitivity(2));
    }

    @Test
    void phishingRoundRewardsEachClueOnceAndKeepsFictionalDomains() {
        PhishingDetectiveGame game = new PhishingDetectiveGame();
        game.startLevel(1, 1);
        assertEquals(5, game.emailsInLevel());
        PhishingDetectiveGame.Scenario email = game.currentEmail();
        assertTrue(email.senderAddress().endsWith(".example"));
        PhishingDetectiveGame.Inspection first = game.inspect("sender");
        assertEquals(25, first.points());
        assertEquals(0, game.inspect("sender").points());
        assertTrue(game.inspect("link").text().contains("Real destination"));
        PhishingDetectiveGame.Verdict verdict = game.classify(true);
        assertTrue(verdict.correct());
        assertFalse(verdict.missedClues().isEmpty());
        assertEquals(150, game.levelScore());
        assertThrows(IllegalStateException.class, () -> game.inspect("subject"));
    }

    @Test
    void phishingDifficultyHintsTimeoutAndPerfectPassRulesWork() {
        PhishingDetectiveGame beginner = new PhishingDetectiveGame();
        beginner.startLevel(1, 0);
        assertEquals(1, beginner.currentRound().found().size());

        PhishingDetectiveGame expert = new PhishingDetectiveGame();
        expert.startLevel(1, 2);
        assertTrue(expert.currentRound().hideAddress());
        assertTrue(expert.hint().toLowerCase().contains("from"));
        assertEquals(0, expert.levelScore());
        assertTrue(expert.tick(45));
        assertTrue(expert.currentRound().done());

        PhishingDetectiveGame perfect = new PhishingDetectiveGame();
        perfect.startLevel(1, 2);
        for (int i = 0; i < perfect.emailsInLevel(); i++) {
            perfect.classify(perfect.currentEmail().phishing());
            if (i < perfect.emailsInLevel() - 1) {
                perfect.nextEmail();
            }
        }
        assertTrue(perfect.finished());
        assertTrue(perfect.levelPassed());
        assertTrue(perfect.perfectLevel());
        assertEquals(5 * PhishingDetectiveGame.CORRECT_POINTS + PhishingDetectiveGame.PERFECT_BONUS,
            perfect.levelScore());
    }

    @Test
    void phishingCampaignScenarioDataIsConsistentAndSafe() {
        for (int level = 1; level <= 5; level++) {
            PhishingDetectiveGame game = new PhishingDetectiveGame();
            game.startLevel(level, 1);
            assertEquals(5, game.emailsInLevel());
            for (int i = 0; i < game.emailsInLevel(); i++) {
                PhishingDetectiveGame.Scenario scenario = game.currentEmail();
                assertEquals(level, scenario.level());
                assertFalse(scenario.phishing() ^ !scenario.clues().isEmpty());
                if (scenario.realLink() != null) {
                    assertTrue(scenario.realLink().endsWith(".example") || scenario.realLink().contains(".example/")
                        || scenario.realLink().endsWith(".test") || scenario.realLink().contains(".test/"));
                }
                if (i < game.emailsInLevel() - 1) {
                    game.classify(scenario.phishing());
                    game.nextEmail();
                }
            }
        }
    }

    @Test
    void hardwareIdentificationAndMatchingAwardPointsAndRevealAfterTwoMisses() {
        HardwareHeroGame game = new HardwareHeroGame();
        game.startLevel(1, 1);
        assertFalse(game.identify("ram").revealed());
        assertTrue(game.identify("ram").revealed());
        assertEquals("ram", game.identification().current().componentId());
        assertEquals(0, game.levelScore());
        assertTrue(game.identify("ram").correct());
        assertEquals(HardwareHeroGame.IDENTIFY_POINTS, game.levelScore());

        game.startLevel(3, 1);
        HardwareHeroGame.MatchPair cpu = game.matching().pairs().get(0);
        assertFalse(game.match("ram", cpu.function()).correct());
        assertEquals(0, game.levelScore());
        assertTrue(game.match("cpu", cpu.function()).correct());
        assertEquals(HardwareHeroGame.MATCH_POINTS, game.levelScore());
    }

    @Test
    void hardwareAssemblyEnforcesBoardOrderCompatibilityAndFlawlessBonus() {
        HardwareHeroGame game = new HardwareHeroGame();
        game.startLevel(5, 1);
        assertEquals("needs_board", game.install("cpu_am5", "cpu").code());
        assertEquals(1, game.assembly().mistakes());
        assertEquals("ok", game.install("board", "motherboard").code());
        assertEquals("incompatible", game.install("cpu_lga", "cpu").code());
        assertEquals("incompatible", game.install("ram_ddr4", "ram").code());
        assertEquals("wrong_slot", game.install("gpu", "cpu").code());
        for (String[] install : new String[][] {
            {"cpu_am5", "cpu"}, {"ram_ddr5", "ram"}, {"gpu", "gpu"},
            {"ssd", "ssd"}, {"psu", "psu"}, {"fan", "fan"}
        }) {
            assertTrue(game.install(install[0], install[1]).success());
        }
        assertTrue(game.assembly().complete());
        assertFalse(game.assembly().flawless());
        assertEquals("already", game.install("fan", "fan").code());
        assertEquals(4, game.assembly().mistakes());

        game.startLevel(2, 0);
        assertTrue(game.assembly().filledSlots().containsKey("motherboard"));
        for (String[] install : new String[][] {
            {"cpu_am5", "cpu"}, {"ram_ddr5", "ram"}, {"gpu", "gpu"}, {"ssd", "ssd"}
        }) {
            assertEquals(100, game.install(install[0], install[1]).points());
        }
        assertTrue(game.assembly().flawless());
        assertEquals(100 * game.assembly().requiredSlots().size() + HardwareHeroGame.FLAWLESS_BONUS,
            game.levelScore());
        assertEquals(150, HardwareHeroGame.FLAWLESS_BONUS);
    }
}

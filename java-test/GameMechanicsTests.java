import java.util.List;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class GameMechanicsTests {
    @Test
    void digitalShieldBuildsDefensesAndRegeneratesServerShields() {
        DigitalShieldGame game = new DigitalShieldGame();
        game.startLevel(1, 0);

        assertFalse(game.canPlace(0, 1));
        assertEquals(0, game.towerCount());
        assertTrue(game.placeTower("shield", 11, 4).contains("online"));
        assertEquals(130, game.energy(), 0.001);
        assertTrue(game.shieldAt(11, 5) == 0);
        game.tick(1);
        assertEquals(6, game.shieldAt(11, 5), 0.001);
        assertFalse(game.placeTower("firewall", 11, 4).contains("online"));

        assertTrue(game.startWave());
        assertEquals(DigitalShieldGame.Phase.ACTIVE, game.phase());
        game.tick(1.1);
        assertTrue(game.activeThreatCount() > 0);
    }

    @Test
    void digitalShieldFirewallPolicyDistinguishesAllowedBlockedAndReviewTraffic() {
        assertEquals(DigitalShieldGame.TrafficDecision.ALLOWED,
            DigitalShieldGame.evaluateFirewallRecord(new DigitalShieldGame.FirewallRecord(
                "10.0.4.21", "203.0.113.10", 443, "Employee web browsing")).decision());
        assertEquals(DigitalShieldGame.TrafficDecision.BLOCKED,
            DigitalShieldGame.evaluateFirewallRecord(new DigitalShieldGame.FirewallRecord(
                "198.51.100.66", "10.0.0.5", 443, "Known-bad source")).decision());
        assertEquals(DigitalShieldGame.TrafficDecision.FLAGGED,
            DigitalShieldGame.evaluateFirewallRecord(new DigitalShieldGame.FirewallRecord(
                "10.0.5.12", "203.0.113.200", 443, "Large upload at 3 AM")).decision());
    }

    @Test
    void packetDeliveryRoutesAndMovesPacketsAcrossTheNetwork() {
        PacketDeliveryGame game = new PacketDeliveryGame();
        game.startLevel(2, 0);

        PacketDeliveryGame.Route route = game.shortestRoute("C1", "S1");
        assertTrue(route.cost() > 0);
        assertEquals("C1", route.nodes().get(0));
        assertEquals("S1", route.nodes().get(route.nodes().size() - 1));
        assertTrue(game.carryingPacket());
        assertEquals("deliver", game.missionTaskType());
        assertTrue(game.moveTo("S1").contains("no direct link"));

        List<String> nodes = route.nodes();
        for (int i = 1; i < nodes.size(); i++) {
            assertTrue(game.moveTo(nodes.get(i)).contains("moving"));
            game.tick(4);
        }

        assertEquals(1, game.deliveredPackets());
        assertEquals(1, game.missionTaskIndex());
        assertEquals("S1", game.routerNode());
        assertTrue(game.carryingPacket());
        assertTrue(game.missionScore() >= 100);
    }

    @Test
    void packetDeliverySwitchLearnsForwardingDecisionAndIdentificationAdvancesTasks() {
        PacketDeliveryGame game = new PacketDeliveryGame();
        game.startLevel(3, 0);
        assertEquals("switch", game.missionTaskType());
        PacketDeliveryGame.ActionResult switchResult =
            game.answerSwitchFrame(game.switchExpectedAnswer());
        assertTrue(switchResult.correct());
        assertEquals("switch", game.missionTaskType());

        game.startLevel(1, 0);
        assertEquals("identify", game.missionTaskType());
        PacketDeliveryGame.ActionResult identified = game.identifyDevice("SW");
        assertTrue(identified.correct());
        assertEquals("identify", game.missionTaskType());
        assertEquals("server", game.missionTarget());
    }
}

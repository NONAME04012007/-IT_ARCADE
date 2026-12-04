import java.util.List;

public final class GameFactory {
    private GameFactory() {}

    public static ArcadeGame create(String id) {
        return switch (id) {
            case "bug_hunter" -> new BugHunterGame();
            case "phishing_detective" -> new PhishingDetectiveGame();
            case "hardware_hero" -> new HardwareHeroGame();
            case "digital_shield" -> new DigitalShieldGame();
            case "password_master" -> new PasswordMasterGame();
            case "packet_delivery" -> new PacketDeliveryGame();
            case "java_debugger" -> new JavaDebuggerGame();
            case "it_word_rain" -> new ItWordRainGame();
            case "code_runner" -> new CodeRunnerGame();
            default -> throw new IllegalArgumentException("Unknown arcade game: " + id);
        };
    }

    public static List<ArcadeGame> createAll() {
        return GameCatalog.all().stream().map(game -> create(game.id())).toList();
    }
}

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public final class DigitalShieldGame extends QuizArcadeGame {
    public enum Phase {
        BUILD,
        ACTIVE,
        COMPLETE,
        FAILED
    }

    public enum TrafficDecision {
        ALLOWED,
        BLOCKED,
        FLAGGED
    }

    public record Tile(int column, int row) {}

    public record TowerInfo(String name, double cost, double range, double damage,
                            double cooldown, double slowFactor, boolean reveals,
                            double pulseDamage, double pulseCooldown, double damageBoost) {}

    public record FirewallRecord(String source, String destination, int port, String note) {}

    public record FirewallResult(TrafficDecision decision, String explanation) {}

    public record Event(String type, String subject, double amount) {}

    private record Point(double x, double y) {}

    private record ThreatInfo(String name, double health, double speed, double leak,
                              boolean stealth, int unlockLevel) {}

    private static final int COLUMNS = 12;
    private static final int ROWS = 8;
    private static final double ENERGY_REGEN = 3.0;
    private static final double SHIELD_CAPACITY = 40.0;
    private static final double SHIELD_REGEN = 6.0;
    private static final double KILL_ENERGY = 8.0;
    private static final double[] START_INTEGRITY = {150, 120, 100};
    private static final double[] SPEED_MULTIPLIER = {0.85, 1.0, 1.2};
    private static final double[] SPAWN_INTERVAL_MULTIPLIER = {1.2, 1.0, 0.85};
    private static final Map<String, TowerInfo> TOWERS = Map.of(
        "firewall", new TowerInfo("Firewall Tower", 50, 3.6, 18, 0.7, 1, false, 0, 0, 1),
        "filter", new TowerInfo("Filter Tower", 40, 3.4, 5, 0.6, 0.5, true, 0, 0, 1),
        "shield", new TowerInfo("Shield Generator", 70, 3.0, 0, 0, 1, false, 0, 0, 1),
        "monitor", new TowerInfo("Monitoring Station", 60, 4.4, 0, 0, 1, true, 0, 0, 1.3),
        "scanner", new TowerInfo("Security Scanner", 90, 5.0, 0, 0, 1, true, 14, 5, 1)
    );
    private static final Map<String, ThreatInfo> THREATS = Map.of(
        "packet", new ThreatInfo("Suspicious Packet", 30, 1.7, 8, false, 1),
        "malware", new ThreatInfo("Malware Indicator", 85, 1.1, 14, false, 2),
        "intruder", new ThreatInfo("Unauthorized Access", 45, 1.5, 12, true, 3),
        "unknown", new ThreatInfo("Unknown Connection", 35, 2.7, 10, false, 4),
        "integrity", new ThreatInfo("Data Integrity Alert", 150, 0.9, 25, false, 5)
    );
    private static final Map<Integer, List<List<Tile>>> MAPS = createMaps();

    private static final class Tower {
        private final String kind;
        private final Tile tile;
        private double cooldown;
        private double pulseCooldown;
        private double boost = 1;

        private Tower(String kind, Tile tile) {
            this.kind = kind;
            this.tile = tile;
            pulseCooldown = TOWERS.get(kind).pulseCooldown();
        }
    }

    private static final class Threat {
        private final String kind;
        private final int pathIndex;
        private final double maxHealth;
        private double health;
        private double distance;
        private double revealTime;
        private double slowFactor = 1;
        private boolean alive = true;

        private Threat(String kind, int pathIndex) {
            this.kind = kind;
            this.pathIndex = pathIndex;
            maxHealth = THREATS.get(kind).health();
            health = maxHealth;
        }
    }

    private static final class ServerNode {
        private final Tile tile;
        private double shield;
        private double shieldMaximum;
        private int hits;

        private ServerNode(Tile tile) {
            this.tile = tile;
        }
    }

    private record Spawn(double time, String kind, int pathIndex) {}

    private int selectedLevel;
    private int selectedDifficulty;
    private Phase phase = Phase.BUILD;
    private double energy;
    private double integrity;
    private double maximumIntegrity;
    private int waveIndex;
    private int waveCount;
    private double waveTime;
    private int spawnIndex;
    private int blockedCount;
    private double score;
    private List<List<Tile>> paths = List.of();
    private final Set<Tile> blockedTiles = new HashSet<>();
    private final List<Tower> towers = new ArrayList<>();
    private final List<Threat> threats = new ArrayList<>();
    private final List<ServerNode> nodes = new ArrayList<>();
    private List<Spawn> spawns = List.of();

    public DigitalShieldGame() {
        super(GameCatalog.get("digital_shield"));
    }

    @Override
    protected void resetGameMode() {
        selectedLevel = level;
        selectedDifficulty = difficulty;
        phase = Phase.BUILD;
        energy = new double[] {200, 160, 130}[difficulty];
        integrity = START_INTEGRITY[difficulty];
        maximumIntegrity = integrity;
        waveIndex = 0;
        waveCount = new int[] {3, 4, 4, 5, 6}[level - 1];
        waveTime = 0;
        spawnIndex = 0;
        blockedCount = 0;
        score = 0;
        towers.clear();
        threats.clear();
        nodes.clear();
        paths = MAPS.get(level);
        blockedTiles.clear();
        for (List<Tile> path : paths) {
            nodes.add(new ServerNode(path.get(path.size() - 1)));
            for (int i = 1; i < path.size(); i++) {
                Tile a = path.get(i - 1);
                Tile b = path.get(i);
                for (int column = Math.min(a.column(), b.column());
                     column <= Math.max(a.column(), b.column()); column++) {
                    for (int row = Math.min(a.row(), b.row());
                         row <= Math.max(a.row(), b.row()); row++) {
                        blockedTiles.add(new Tile(column, row));
                    }
                }
            }
        }
        spawns = List.of();
    }

    public Phase phase() {
        return phase;
    }

    public double energy() {
        return energy;
    }

    public double integrity() {
        return integrity;
    }

    public double maximumIntegrity() {
        return maximumIntegrity;
    }

    public int currentWave() {
        return Math.min(waveIndex + 1, waveCount);
    }

    public int waveCount() {
        return waveCount;
    }

    public int blockedCount() {
        return blockedCount;
    }

    public int activeThreatCount() {
        return threats.size();
    }

    public int towerCount() {
        return towers.size();
    }

    public int protectedNodeCount() {
        int count = 0;
        for (ServerNode node : nodes) {
            if (node.hits == 0) {
                count++;
            }
        }
        return count;
    }

    public int serverNodeCount() {
        return nodes.size();
    }

    public double score() {
        return score;
    }

    public double shieldAt(int column, int row) {
        return nodes.stream()
            .filter(node -> node.tile.equals(new Tile(column, row)))
            .mapToDouble(node -> node.shield)
            .findFirst().orElse(0);
    }

    public static Map<String, TowerInfo> towerTypes() {
        return TOWERS;
    }

    public static Map<String, FirewallResult> evaluateFirewallRecords() {
        FirewallRecord[] samples = {
            new FirewallRecord("10.0.4.21", "203.0.113.10", 443, "Staff web browsing"),
            new FirewallRecord("203.0.113.99", "10.0.0.20", 23, "Outside Telnet request"),
            new FirewallRecord("10.0.5.12", "203.0.113.200", 443, "Large upload at 3 AM")
        };
        Map<String, FirewallResult> result = new HashMap<>();
        for (FirewallRecord record : samples) {
            result.put(record.note(), evaluateFirewallRecord(record));
        }
        return Map.copyOf(result);
    }

    public static FirewallResult evaluateFirewallRecord(FirewallRecord record) {
        if (record == null) {
            throw new IllegalArgumentException("A firewall record is required.");
        }
        String source = record.source();
        String destination = record.destination();
        if ("198.51.100.66".equals(source) || "198.51.100.77".equals(source)) {
            return new FirewallResult(TrafficDecision.BLOCKED,
                "Traffic from a known-bad source is blocked regardless of port.");
        }
        boolean staff = source != null && source.startsWith("10.");
        boolean publicWeb = "10.0.0.5".equals(destination)
            && (record.port() == 80 || record.port() == 443);
        if ((staff && (record.port() == 80 || record.port() == 443 || record.port() == 53))
            || publicWeb) {
            if (record.note() != null
                && (record.note().toLowerCase().contains("large")
                    || record.note().toLowerCase().contains("failed login")
                    || record.note().toLowerCase().contains("flood")
                    || record.note().toLowerCase().contains("beacon"))) {
                return new FirewallResult(TrafficDecision.FLAGGED,
                    "The port is permitted, but the traffic pattern needs review.");
            }
            return new FirewallResult(TrafficDecision.ALLOWED,
                "The traffic matches the staff web/DNS or public web-server allow rule.");
        }
        boolean external = source == null || !source.startsWith("10.");
        if (external && (record.port() == 22 || record.port() == 23
            || record.port() == 445 || record.port() == 3389)) {
            return new FirewallResult(TrafficDecision.BLOCKED,
                "Outside access to internal administrative and file-sharing services is blocked.");
        }
        return new FirewallResult(TrafficDecision.FLAGGED,
            "The traffic is unusual or not explicitly covered by policy; send it for review.");
    }

    public boolean canPlace(int column, int row) {
        Tile tile = new Tile(column, row);
        return column >= 0 && column < COLUMNS && row >= 0 && row < ROWS
            && !blockedTiles.contains(tile)
            && towers.stream().noneMatch(tower -> tower.tile.equals(tile));
    }

    public String placeTower(String kind, int column, int row) {
        TowerInfo info = TOWERS.get(kind);
        if (info == null) {
            throw new IllegalArgumentException("Unknown tower type: " + kind);
        }
        if (phase != Phase.BUILD) {
            return "Build defenses between waves.";
        }
        if (!canPlace(column, row)) {
            return "Choose an empty tile away from the data paths.";
        }
        if (energy < info.cost()) {
            return "Not enough energy for " + info.name() + ".";
        }
        towers.add(new Tower(kind, new Tile(column, row)));
        energy -= info.cost();
        return info.name() + " online.";
    }

    public boolean startWave() {
        if (phase != Phase.BUILD || waveIndex >= waveCount) {
            return false;
        }
        phase = Phase.ACTIVE;
        waveTime = 0;
        spawnIndex = 0;
        spawns = makeWave(waveIndex);
        return true;
    }

    public List<Event> tick(double seconds) {
        if (!Double.isFinite(seconds) || seconds < 0) {
            throw new IllegalArgumentException("Elapsed time must be finite and non-negative.");
        }
        List<Event> events = new ArrayList<>();
        if (phase == Phase.COMPLETE || phase == Phase.FAILED || seconds == 0) {
            return events;
        }
        energy += ENERGY_REGEN * seconds;
        refreshNodeShields(seconds);
        if (phase != Phase.ACTIVE) {
            return events;
        }
        waveTime += seconds;
        while (spawnIndex < spawns.size() && spawns.get(spawnIndex).time() <= waveTime) {
            Spawn spawn = spawns.get(spawnIndex++);
            threats.add(new Threat(spawn.kind(), spawn.pathIndex()));
            events.add(new Event("spawn", spawn.kind(), spawn.pathIndex()));
        }

        for (Tower tower : towers) {
            tower.boost = 1;
        }
        for (Tower monitor : towers) {
            if (monitor.kind.equals("monitor")) {
                for (Tower other : towers) {
                    if (other != monitor && distance(monitor.tile, other.tile)
                        <= TOWERS.get("monitor").range()) {
                        other.boost = Math.max(other.boost, TOWERS.get("monitor").damageBoost());
                    }
                }
            }
        }
        for (Tower tower : towers) {
            TowerInfo config = TOWERS.get(tower.kind);
            tower.cooldown = Math.max(0, tower.cooldown - seconds);
            if (config.reveals() || config.slowFactor() < 1) {
                for (Threat threat : threats) {
                    if (threat.alive && distance(tower.tile, position(threat))
                        <= config.range()) {
                        if (config.reveals()) {
                            threat.revealTime = Math.max(threat.revealTime, 0.4);
                        }
                        if (config.slowFactor() < 1) {
                            threat.slowFactor = Math.min(threat.slowFactor, config.slowFactor());
                        }
                    }
                }
            }
            if (config.pulseDamage() > 0) {
                tower.pulseCooldown -= seconds;
                if (tower.pulseCooldown <= 0) {
                    tower.pulseCooldown = config.pulseCooldown();
                    events.add(new Event("pulse", tower.kind, 0));
                    for (Threat threat : threats) {
                        if (threat.alive && distance(tower.tile, position(threat))
                            <= config.range()) {
                            threat.revealTime = Math.max(threat.revealTime, 0.8);
                            damage(threat, config.pulseDamage() * tower.boost, events);
                        }
                    }
                }
            }
            if (config.damage() > 0 && tower.cooldown <= 0) {
                Threat target = threats.stream()
                    .filter(threat -> threat.alive
                        && (!THREATS.get(threat.kind).stealth() || threat.revealTime > 0)
                        && distance(tower.tile, position(threat)) <= config.range())
                    .max(Comparator.comparingDouble(this::progress))
                    .orElse(null);
                if (target != null) {
                    tower.cooldown = config.cooldown();
                    events.add(new Event("shot", tower.kind, config.damage() * tower.boost));
                    damage(target, config.damage() * tower.boost, events);
                }
            }
        }

        for (Threat threat : new ArrayList<>(threats)) {
            if (!threat.alive) {
                continue;
            }
            threat.revealTime = Math.max(0, threat.revealTime - seconds);
            double speed = THREATS.get(threat.kind).speed()
                * SPEED_MULTIPLIER[selectedDifficulty] * threat.slowFactor;
            threat.distance += speed * seconds;
            threat.slowFactor = 1;
            double pathLength = pathLength(paths.get(threat.pathIndex));
            if (threat.distance >= pathLength) {
                threat.alive = false;
                ServerNode node = nodes.get(threat.pathIndex);
                double leak = THREATS.get(threat.kind).leak();
                double absorbed = Math.min(node.shield, leak);
                node.shield -= absorbed;
                double through = leak - absorbed;
                if (through > 0) {
                    node.hits++;
                    integrity -= through;
                }
                events.add(new Event("leak", threat.kind, through));
            }
        }
        threats.removeIf(threat -> !threat.alive);
        if (integrity <= 0) {
            phase = Phase.FAILED;
            events.add(new Event("failed", "integrity", integrity));
        } else if (spawnIndex == spawns.size() && threats.isEmpty()) {
            waveIndex++;
            if (waveIndex >= waveCount) {
                phase = Phase.COMPLETE;
                int nodeBonus = 100 * protectedNodeCount();
                score += 100 + nodeBonus;
                events.add(new Event("complete", "defense", nodeBonus));
            } else {
                phase = Phase.BUILD;
                score += 100;
                events.add(new Event("wave-cleared", Integer.toString(waveIndex), 100));
            }
        }
        return List.copyOf(events);
    }

    private void refreshNodeShields(double seconds) {
        for (ServerNode node : nodes) {
            int generators = 0;
            for (Tower tower : towers) {
                if (tower.kind.equals("shield") && distance(tower.tile, node.tile)
                    <= TOWERS.get("shield").range()) {
                    generators++;
                }
            }
            node.shieldMaximum = SHIELD_CAPACITY * generators;
            node.shield = Math.min(node.shieldMaximum,
                node.shield + SHIELD_REGEN * generators * seconds);
        }
    }

    private void damage(Threat threat, double amount, List<Event> events) {
        threat.health -= amount;
        if (threat.health <= 0 && threat.alive) {
            threat.alive = false;
            blockedCount++;
            score += 20;
            energy += KILL_ENERGY;
            events.add(new Event("blocked", threat.kind, amount));
        }
    }

    private List<Spawn> makeWave(int index) {
        List<String> unlocked = new ArrayList<>();
        for (Map.Entry<String, ThreatInfo> entry : THREATS.entrySet()) {
            if (entry.getValue().unlockLevel() <= selectedLevel) {
                unlocked.add(entry.getKey());
            }
        }
        unlocked.sort(Comparator.comparingInt(kind -> THREATS.get(kind).unlockLevel()));
        int count = 5 + selectedLevel + 2 * index;
        double interval = 1.1 * SPAWN_INTERVAL_MULTIPLIER[selectedDifficulty];
        List<Spawn> wave = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            String kind = unlocked.get(Math.min(unlocked.size() - 1, Math.min(index + 1, 1)));
            if (index == waveCount - 1 && i < unlocked.size()) {
                kind = unlocked.get(i);
            }
            wave.add(new Spawn(i * interval, kind, i % paths.size()));
        }
        return List.copyOf(wave);
    }

    private Point position(Threat threat) {
        List<Tile> path = paths.get(threat.pathIndex);
        double remaining = threat.distance;
        for (int i = 1; i < path.size(); i++) {
            Tile a = path.get(i - 1);
            Tile b = path.get(i);
            double segmentLength = distance(a, b);
            if (remaining <= segmentLength) {
                double fraction = segmentLength == 0 ? 0 : remaining / segmentLength;
                return new Point(a.column() + (b.column() - a.column()) * fraction,
                    a.row() + (b.row() - a.row()) * fraction);
            }
            remaining -= segmentLength;
        }
        Tile end = path.get(path.size() - 1);
        return new Point(end.column(), end.row());
    }

    private double progress(Threat threat) {
        return threat.distance / pathLength(paths.get(threat.pathIndex));
    }

    private static double distance(Tile a, Tile b) {
        return Math.hypot(a.column() - b.column(), a.row() - b.row());
    }

    private static double distance(Tile a, Point b) {
        return Math.hypot(a.column() - b.x(), a.row() - b.y());
    }

    private static double pathLength(List<Tile> path) {
        double length = 0;
        for (int i = 1; i < path.size(); i++) {
            length += distance(path.get(i - 1), path.get(i));
        }
        return length;
    }

    private static Map<Integer, List<List<Tile>>> createMaps() {
        Map<Integer, List<List<Tile>>> result = new HashMap<>();
        result.put(1, List.of(List.of(new Tile(0, 1), new Tile(4, 1),
            new Tile(4, 5), new Tile(11, 5))));
        result.put(2, List.of(List.of(new Tile(0, 6), new Tile(3, 6),
            new Tile(3, 2), new Tile(8, 2), new Tile(8, 4), new Tile(11, 4))));
        result.put(3, List.of(
            List.of(new Tile(0, 1), new Tile(7, 1), new Tile(7, 6)),
            List.of(new Tile(0, 6), new Tile(3, 6), new Tile(3, 3), new Tile(11, 3)),
            List.of(new Tile(11, 7), new Tile(9, 7), new Tile(9, 5), new Tile(5, 5))));
        result.put(4, List.of(
            List.of(new Tile(0, 0), new Tile(5, 0), new Tile(5, 3), new Tile(10, 3), new Tile(10, 7)),
            List.of(new Tile(0, 7), new Tile(2, 7), new Tile(2, 4), new Tile(7, 4),
                new Tile(7, 6), new Tile(11, 6))));
        result.put(5, List.of(
            List.of(new Tile(0, 1), new Tile(6, 1), new Tile(6, 4)),
            List.of(new Tile(0, 6), new Tile(4, 6), new Tile(4, 4), new Tile(6, 4)),
            List.of(new Tile(11, 1), new Tile(8, 1), new Tile(8, 4), new Tile(6, 4))));
        return Map.copyOf(result);
    }
}

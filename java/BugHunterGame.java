import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

public final class BugHunterGame extends QuizArcadeGame {
    public static final int TERMINAL_CAPTURES = 2;
    public static final double REACTOR_HOLD_SECONDS = 3.0;
    public static final double NET_NEAR = 0.5;
    public static final double NET_MAX_REACH = 3.6;
    public static final double NET_HALF_WIDTH = 1.4;
    public static final double NET_HEIGHT = 2.2;
    private static final String[] CARRIERS = {"hopper", "armored", "elite"};
    private static final Map<String, Integer> CAPTURE_POINTS =
        Map.of("basic", 10, "speed", 15, "hopper", 20, "armored", 25, "elite", 40);
    private static final double[] SPEED_MULTIPLIER = {0.8, 1.0, 1.3};
    private static final int[] ALIVE_BONUS = {0, 0, 1};
    private static final double[] INTERVAL_MULTIPLIER = {1.25, 1.0, 0.8};
    private static final List<MissionSpec> MISSIONS = List.of(
        new MissionSpec(22, mapOf("basic", 10), 2.2, 4, 0, 0, false),
        new MissionSpec(24, mapOf("basic", 6, "speed", 6), 1.8, 5, 3, 0, false),
        new MissionSpec(26, mapOf("speed", 3, "hopper", 4, "armored", 2), 1.7, 5, 0, 3, false),
        new MissionSpec(26, mapOf("speed", 3, "hopper", 4, "armored", 3, "elite", 1),
            1.5, 6, 0, 4, false),
        new MissionSpec(28, mapOf("basic", 3, "speed", 3, "hopper", 3, "armored", 3, "elite", 3),
            1.3, 7, 0, 5, true)
    );

    private Mission mission;
    private NetState net;

    public BugHunterGame() {
        super(GameCatalog.get("bug_hunter"));
    }

    @Override
    protected int pointsForCorrectAnswer() {
        return 110;
    }

    @Override
    protected void resetGameMode() {
        mission = new Mission(level, difficulty);
        net = new NetState();
    }

    public Mission mission() {
        ensureStarted();
        return mission;
    }

    public NetState net() {
        ensureStarted();
        return net;
    }

    public boolean triggerNet() {
        ensureStarted();
        return net.trigger();
    }

    public void advanceNet(double seconds) {
        ensureStarted();
        net.update(seconds);
    }

    public boolean netHits(double originX, double originZ, double facingDegrees,
                           double targetX, double targetZ, double targetRadius, double targetHeight) {
        ensureStarted();
        return net.hits(originX, originZ, facingDegrees, targetX, targetZ, targetRadius, targetHeight);
    }

    public boolean netHits(double originX, double originZ, double facingDegrees,
                           double pitchDegrees, double originHeight, double targetX,
                           double targetZ, double targetRadius, double targetHeight) {
        ensureStarted();
        return net.hits(originX, originZ, facingDegrees, pitchDegrees, originHeight,
            targetX, targetZ, targetRadius, targetHeight);
    }

    private static Map<String, Integer> mapOf(Object... pairs) {
        Map<String, Integer> values = new LinkedHashMap<>();
        for (int i = 0; i < pairs.length; i += 2) {
            values.put((String) pairs[i], (Integer) pairs[i + 1]);
        }
        return Collections.unmodifiableMap(values);
    }

    public record MissionSpec(int arenaSize, Map<String, Integer> quota, double spawnInterval,
                              int maxAlive, int terminals, int fragments, boolean reactor) {
        public MissionSpec {
            quota = Collections.unmodifiableMap(new LinkedHashMap<>(quota));
        }
    }

    public record CaptureResult(List<String> events, int pointsAwarded) {
        public CaptureResult {
            events = List.copyOf(events);
        }
    }

    public static final class Mission {
        private final int level;
        private final int difficulty;
        private final MissionSpec spec;
        private final Map<String, Integer> captured = new LinkedHashMap<>();
        private final List<Integer> terminalProgress = new ArrayList<>();
        private int fragmentsDropped;
        private int fragmentsCollected;
        private int escaped;
        private int lives = 3;
        private double reactorTime;

        private Mission(int level, int difficulty) {
            this.level = level;
            this.difficulty = difficulty;
            spec = MISSIONS.get(level - 1);
            spec.quota().keySet().forEach(type -> captured.put(type, 0));
            for (int i = 0; i < spec.terminals(); i++) {
                terminalProgress.add(0);
            }
        }

        public MissionSpec spec() { return spec; }
        public int lives() { return lives; }
        public int escaped() { return escaped; }
        public int fragmentsDropped() { return fragmentsDropped; }
        public int fragmentsCollected() { return fragmentsCollected; }
        public double reactorTime() { return reactorTime; }
        public Map<String, Integer> captured() { return Map.copyOf(captured); }
        public List<Integer> terminalProgress() { return List.copyOf(terminalProgress); }
        public int maxAlive() { return spec.maxAlive() + ALIVE_BONUS[difficulty]; }
        public double spawnInterval() { return spec.spawnInterval() * INTERVAL_MULTIPLIER[difficulty]; }
        public double bugSpeedMultiplier() { return SPEED_MULTIPLIER[difficulty]; }

        public Map<String, Integer> needs(Map<String, Integer> alive) {
            Map<String, Integer> remaining = new LinkedHashMap<>();
            spec.quota().forEach((type, quota) ->
                remaining.put(type, quota - captured.get(type) - alive.getOrDefault(type, 0)));
            return Map.copyOf(remaining);
        }

        public String chooseSpawn(Map<String, Integer> alive, Random random) {
            if (alive.values().stream().mapToInt(Integer::intValue).sum() >= maxAlive()) {
                return null;
            }
            Map<String, Integer> remaining = needs(alive);
            List<String> eligible = new ArrayList<>();
            int total = 0;
            for (Map.Entry<String, Integer> item : remaining.entrySet()) {
                if (item.getValue() > 0) {
                    eligible.add(item.getKey());
                    total += item.getValue();
                }
            }
            if (eligible.isEmpty() && quotaDone() && !terminalsDone()
                && alive.values().stream().mapToInt(Integer::intValue).sum() == 0) {
                return spec.quota().keySet().iterator().next();
            }
            if (eligible.isEmpty()) {
                return null;
            }
            int pick = random.nextInt(total);
            for (String type : eligible) {
                pick -= remaining.get(type);
                if (pick < 0) {
                    return type;
                }
            }
            throw new IllegalStateException("Unable to select a bug to spawn.");
        }

        public CaptureResult capture(String bugType, Integer terminalIndex) {
            if (!spec.quota().containsKey(bugType)) {
                throw new IllegalArgumentException("Bug type is not part of this mission: " + bugType);
            }
            List<String> events = new ArrayList<>();
            events.add("capture");
            captured.compute(bugType, (ignored, count) -> count + 1);
            if (terminalIndex != null && !terminalProgress.isEmpty()) {
                if (terminalIndex < 0 || terminalIndex >= terminalProgress.size()) {
                    throw new IndexOutOfBoundsException("Unknown terminal: " + terminalIndex);
                }
                int progress = terminalProgress.get(terminalIndex);
                if (progress < TERMINAL_CAPTURES) {
                    terminalProgress.set(terminalIndex, progress + 1);
                    events.add("terminal_progress");
                    if (progress + 1 == TERMINAL_CAPTURES) {
                        events.add("terminal_restored");
                    }
                }
            }
            if (isCarrier(bugType) && fragmentsDropped < spec.fragments()) {
                fragmentsDropped++;
                events.add("fragment_drop");
            }
            return new CaptureResult(events, CAPTURE_POINTS.get(bugType));
        }

        public List<String> collectFragment() {
            if (fragmentsCollected >= fragmentsDropped) {
                throw new IllegalStateException("There is no dropped fragment to collect.");
            }
            fragmentsCollected++;
            List<String> events = new ArrayList<>();
            events.add("fragment");
            if (level == 3 && fragmentsCollected == 1) {
                events.add("null_hint");
            }
            if (level == 4 && fragmentsCollected == spec.fragments()) {
                events.add("null_reveal");
            }
            return List.copyOf(events);
        }

        public boolean escape() {
            escaped++;
            lives = Math.max(0, lives - 1);
            return lives == 0;
        }

        public boolean updateReactor(boolean onPad, double seconds) {
            if (!reactorPhase()) {
                return false;
            }
            double elapsed = Math.max(0, seconds);
            reactorTime = onPad ? reactorTime + elapsed : Math.max(0, reactorTime - elapsed);
            return reactorTime >= REACTOR_HOLD_SECONDS;
        }

        public boolean quotaDone() {
            return spec.quota().entrySet().stream()
                .allMatch(item -> captured.get(item.getKey()) >= item.getValue());
        }

        public boolean terminalsDone() {
            return terminalProgress.stream().allMatch(progress -> progress >= TERMINAL_CAPTURES);
        }

        public boolean fragmentsDone() {
            return fragmentsCollected >= spec.fragments();
        }

        public boolean objectivesDone() {
            return quotaDone() && terminalsDone() && fragmentsDone();
        }

        public boolean reactorPhase() {
            return spec.reactor() && objectivesDone();
        }

        public boolean complete() {
            return objectivesDone() && (!spec.reactor() || reactorTime >= REACTOR_HOLD_SECONDS);
        }

        public List<String> objectiveLines() {
            List<String> lines = new ArrayList<>();
            spec.quota().forEach((type, count) ->
                lines.add(Character.toUpperCase(type.charAt(0)) + type.substring(1) + " bugs "
                    + Math.min(captured.get(type), count) + "/" + count));
            if (spec.terminals() > 0) {
                long repaired = terminalProgress.stream().filter(p -> p >= TERMINAL_CAPTURES).count();
                lines.add("Terminals restored " + repaired + "/" + spec.terminals());
            }
            if (spec.fragments() > 0) {
                lines.add("Fragments " + fragmentsCollected + "/" + spec.fragments());
            }
            if (spec.reactor() && objectivesDone()) {
                lines.add(String.format("REACTOR PAD %.0f/%.0fs", reactorTime, REACTOR_HOLD_SECONDS));
            }
            return List.copyOf(lines);
        }

        private static boolean isCarrier(String type) {
            for (String carrier : CARRIERS) {
                if (carrier.equals(type)) {
                    return true;
                }
            }
            return false;
        }
    }

    public static final class NetState {
        public enum Phase { IDLE, EXPAND, HOLD, RETRACT }
        private static final double EXPAND_SECONDS = 0.14;
        private static final double HOLD_SECONDS = 0.14;
        private static final double RETRACT_SECONDS = 0.20;
        private static final double COOLDOWN_SECONDS = 0.55;
        private Phase phase = Phase.IDLE;
        private double phaseTime;
        private double cooldown;

        public Phase phase() { return phase; }
        public double cooldown() { return cooldown; }

        public boolean trigger() {
            if (phase != Phase.IDLE || cooldown > 0) {
                return false;
            }
            phase = Phase.EXPAND;
            phaseTime = 0;
            return true;
        }

        public void update(double seconds) {
            double elapsed = Math.max(0, seconds);
            cooldown = Math.max(0, cooldown - elapsed);
            phaseTime += elapsed;
            while (phase != Phase.IDLE && phaseTime >= phaseDuration()) {
                phaseTime -= phaseDuration();
                phase = switch (phase) {
                    case EXPAND -> Phase.HOLD;
                    case HOLD -> Phase.RETRACT;
                    case RETRACT -> Phase.IDLE;
                    case IDLE -> Phase.IDLE;
                };
                if (phase == Phase.IDLE) {
                    phaseTime = 0;
                    cooldown = COOLDOWN_SECONDS;
                }
            }
        }

        public boolean active() {
            return phase == Phase.EXPAND || phase == Phase.HOLD;
        }

        public double reach() {
            double extension = switch (phase) {
                case EXPAND -> phaseTime / EXPAND_SECONDS;
                case HOLD -> 1.0;
                case RETRACT -> 1.0 - phaseTime / RETRACT_SECONDS;
                case IDLE -> 0.0;
            };
            return NET_NEAR + (NET_MAX_REACH - NET_NEAR) * Math.max(0, Math.min(1, extension));
        }

        public boolean hits(double originX, double originZ, double facingDegrees,
                            double targetX, double targetZ, double targetRadius, double targetHeight) {
            if (!active() || targetHeight > NET_HEIGHT) {
                return false;
            }
            double angle = Math.toRadians(facingDegrees);
            double forwardX = Math.sin(angle);
            double forwardZ = Math.cos(angle);
            double rightX = Math.cos(angle);
            double rightZ = -Math.sin(angle);
            double dx = targetX - originX;
            double dz = targetZ - originZ;
            double forward = dx * forwardX + dz * forwardZ;
            double side = dx * rightX + dz * rightZ;
            return forward >= NET_NEAR - targetRadius && forward <= reach() + targetRadius
                && Math.abs(side) <= NET_HALF_WIDTH + targetRadius;
        }

        public boolean hits(double originX, double originZ, double facingDegrees,
                            double pitchDegrees, double originHeight, double targetX,
                            double targetZ, double targetRadius, double targetHeight) {
            if (!active() || targetHeight < 0 || targetHeight > NET_HEIGHT) {
                return false;
            }
            double yaw = Math.toRadians(facingDegrees);
            double pitch = Math.toRadians(pitchDegrees);
            double dx = targetX - originX;
            double dz = targetZ - originZ;
            double height = targetHeight - originHeight;
            double forward = dx * Math.sin(yaw) * Math.cos(pitch)
                + dz * Math.cos(yaw) * Math.cos(pitch)
                + height * Math.sin(pitch);
            double side = dx * Math.cos(yaw) - dz * Math.sin(yaw);
            double vertical = -dx * Math.sin(yaw) * Math.sin(pitch)
                + height * Math.cos(pitch)
                - dz * Math.cos(yaw) * Math.sin(pitch);
            return forward >= NET_NEAR - targetRadius && forward <= reach() + targetRadius
                && Math.abs(side) <= NET_HALF_WIDTH + targetRadius
                && Math.abs(vertical) <= targetRadius + 0.45;
        }

        private double phaseDuration() {
            return switch (phase) {
                case EXPAND -> EXPAND_SECONDS;
                case HOLD -> HOLD_SECONDS;
                case RETRACT -> RETRACT_SECONDS;
                case IDLE -> Double.POSITIVE_INFINITY;
            };
        }
    }
}

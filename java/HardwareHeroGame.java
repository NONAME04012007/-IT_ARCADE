import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

public final class HardwareHeroGame extends QuizArcadeGame {
    public static final int INSTALL_POINTS = 100;
    public static final int IDENTIFY_POINTS = 50;
    public static final int MATCH_POINTS = 50;
    public static final int INCORRECT_PENALTY = 20;
    public static final int FLAWLESS_BONUS = 150;
    private static final List<String> PART_ORDER =
        List.of("cpu", "ram", "motherboard", "gpu", "ssd", "hdd", "psu", "fan");
    private static final Map<String, Component> COMPONENTS = components();
    private static final Map<Integer, List<MatchPair>> MATCH_SETS = matchSets();
    private IdentificationSession identification;
    private MatchSession matching;
    private Assembly assembly;
    private int levelHints;

    public HardwareHeroGame() {
        super(GameCatalog.get("hardware_hero"));
    }

    @Override
    protected int pointsForCorrectAnswer() {
        return 120;
    }

    @Override
    protected void resetGameMode() {
        identification = level == 1 ? new IdentificationSession() : null;
        matching = MATCH_SETS.containsKey(level) ? new MatchSession(MATCH_SETS.get(level)) : null;
        assembly = level == 2 || level == 5 ? new Assembly(level) : null;
        levelHints = 0;
    }

    public static Map<String, Component> components() {
        Map<String, Component> parts = new LinkedHashMap<>();
        parts.put("cpu", new Component("CPU (Processor)", "CPU",
            "Executes program instructions and processes data."));
        parts.put("ram", new Component("RAM (Memory)", "RAM",
            "Temporarily stores data used by running programs; contents are lost when power is off."));
        parts.put("motherboard", new Component("Motherboard", "Motherboard",
            "The main circuit board that connects components and lets them communicate."));
        parts.put("gpu", new Component("GPU (Graphics Card)", "GPU",
            "Processes graphics and renders images to the display."));
        parts.put("ssd", new Component("SSD (Solid State Drive)", "SSD",
            "Persistent flash storage with no moving parts; keeps data when power is off."));
        parts.put("hdd", new Component("HDD (Hard Disk Drive)", "HDD",
            "Persistent magnetic storage on spinning platters; large and inexpensive, but slower."));
        parts.put("psu", new Component("PSU (Power Supply Unit)", "PSU",
            "Converts mains AC electricity into stable DC power for every component."));
        parts.put("fan", new Component("Cooling Fan", "Fan",
            "Moves air across components to carry heat away and prevent overheating."));
        return Map.copyOf(parts);
    }

    public static List<String> partOrder() { return PART_ORDER; }
    public static Map<String, Component> parts() { return COMPONENTS; }

    public static List<IdentificationPrompt> identificationPrompts() {
        List<IdentificationPrompt> prompts = new ArrayList<>();
        for (int i = 0; i < PART_ORDER.size(); i++) {
            String id = PART_ORDER.get(i);
            Component part = COMPONENTS.get(id);
            String prompt = i % 2 == 0 ? "Click the " + part.name() + "."
                : "Click the component that: " + lowerFirst(part.function());
            prompts.add(new IdentificationPrompt(id, prompt));
        }
        return List.copyOf(prompts);
    }

    public static Map<Integer, List<MatchPair>> matchSets() {
        Map<Integer, List<MatchPair>> sets = new LinkedHashMap<>();
        sets.put(3, List.of(
            new MatchPair("cpu", "Processes program instructions."),
            new MatchPair("ram", "Temporarily holds data for programs that are running."),
            new MatchPair("gpu", "Processes graphics and draws the image on the screen."),
            new MatchPair("motherboard", "Connects all components so they can communicate.")
        ));
        sets.put(4, List.of(
            new MatchPair("ssd", "Fast flash storage, no moving parts; keeps files when powered off."),
            new MatchPair("hdd", "Spinning magnetic platters: big, inexpensive capacity for archives."),
            new MatchPair("ram", "Very fast but forgets everything when power is lost."),
            new MatchPair("psu", "Supplies electrical power to every part; it is not storage.")
        ));
        return Map.copyOf(sets);
    }

    public IdentificationSession identification() {
        ensureStarted();
        if (identification == null) {
            throw new IllegalStateException("Component identification is used in level 1.");
        }
        return identification;
    }

    public MatchSession matching() {
        ensureStarted();
        if (matching == null) {
            throw new IllegalStateException("Component matching is used in levels 3 and 4.");
        }
        return matching;
    }

    public Assembly assembly() {
        ensureStarted();
        if (assembly == null) {
            throw new IllegalStateException("Hardware assembly is used in levels 2 and 5.");
        }
        return assembly;
    }

    public int levelHints() { return levelHints; }

    public String hint() {
        ensureStarted();
        levelHints++;
        levelScore = Math.max(0, levelScore - 10);
        if (assembly != null) {
            return assembly.hint();
        }
        if (identification != null) {
            return "Look for the part whose function matches: "
                + COMPONENTS.get(identification.current().componentId()).function();
        }
        return matching.hint();
    }

    public IdentificationResult identify(String componentId) {
        ensureStarted();
        IdentificationResult result = identification().answer(componentId);
        if (result.points() > 0) {
            levelScore += result.points();
        }
        return result;
    }

    public MatchResult match(String componentId, String functionText) {
        ensureStarted();
        MatchResult result = matching().answer(componentId, functionText);
        if (result.correct()) {
            levelScore += result.points();
        }
        return result;
    }

    public InstallResult install(String partId, String slot) {
        ensureStarted();
        InstallResult result = assembly().install(partId, slot);
        levelScore = Math.max(0, levelScore + result.points());
        if (result.success() && assembly.complete() && assembly.claimFlawlessBonus()) {
            levelScore += FLAWLESS_BONUS;
        }
        return result;
    }

    public record Component(String name, String shortName, String function) {}
    public record IdentificationPrompt(String componentId, String prompt) {}
    public record MatchPair(String componentId, String function) {}
    public record IdentificationResult(boolean correct, boolean revealed, boolean complete, int points,
                                       String message) {}
    public record MatchResult(boolean correct, boolean complete, int points, String message) {}
    public record Part(String id, String componentId, String label, String specification,
                       boolean compatible, String incompatibilityReason) {}
    public record InstallResult(boolean success, String code, int points, String message,
                                int mistakes, boolean complete, boolean flawless) {}

    public static final class IdentificationSession {
        private final List<IdentificationPrompt> prompts = identificationPrompts();
        private int index;
        private int attempts;
        private int mistakes;

        public IdentificationPrompt current() {
            if (complete()) {
                throw new IllegalStateException("All components have been identified.");
            }
            return prompts.get(index);
        }
        public int index() { return index; }
        public int mistakes() { return mistakes; }
        public boolean complete() { return index >= prompts.size(); }

        public IdentificationResult answer(String componentId) {
            if (complete()) {
                throw new IllegalStateException("All components have been identified.");
            }
            String expected = current().componentId();
            if (expected.equals(componentId)) {
                index++;
                attempts = 0;
                return new IdentificationResult(true, false, complete(), IDENTIFY_POINTS,
                    COMPONENTS.get(expected).name() + " identified. " + COMPONENTS.get(expected).function());
            }
            mistakes++;
            attempts++;
            boolean reveal = attempts >= 2;
            String message = reveal
                ? "The answer is " + COMPONENTS.get(expected).name() + ". " + COMPONENTS.get(expected).function()
                : "That is not the best match. Check what the prompt says the component does.";
            if (reveal) {
                index++;
                attempts = 0;
            }
            return new IdentificationResult(false, reveal, complete(), 0, message);
        }
    }

    public static final class MatchSession {
        private final List<MatchPair> pairs;
        private final Set<String> matched = new LinkedHashSet<>();
        private int mistakes;

        private MatchSession(List<MatchPair> pairs) { this.pairs = List.copyOf(pairs); }
        public List<MatchPair> pairs() { return pairs; }
        public Set<String> matchedComponents() { return Set.copyOf(matched); }
        public int mistakes() { return mistakes; }
        public boolean complete() { return matched.size() == pairs.size(); }

        public MatchResult answer(String componentId, String functionText) {
            if (complete()) {
                throw new IllegalStateException("All component functions have been matched.");
            }
            MatchPair expected = pairs.stream()
                .filter(pair -> pair.function().equals(functionText)).findFirst()
                .orElseThrow(() -> new IllegalArgumentException("Unknown component function."));
            if (matched.contains(expected.componentId())) {
                return new MatchResult(false, false, 0, "That pair has already been matched.");
            }
            if (!expected.componentId().equals(componentId)) {
                mistakes++;
                return new MatchResult(false, false, 0, "Those cards do not match. Try again.");
            }
            matched.add(expected.componentId());
            return new MatchResult(true, complete(), MATCH_POINTS,
                COMPONENTS.get(componentId).shortName() + ": " + expected.function());
        }

        public String hint() {
            MatchPair next = pairs.stream().filter(pair -> !matched.contains(pair.componentId())).findFirst()
                .orElseThrow(() -> new IllegalStateException("All component functions have been matched."));
            return "Match " + COMPONENTS.get(next.componentId()).shortName() + " with: " + next.function();
        }
    }

    public static final class Assembly {
        private static final Map<Integer, List<String>> REQUIRED = Map.of(
            2, List.of("cpu", "ram", "gpu", "ssd"),
            5, List.of("motherboard", "cpu", "ram", "gpu", "ssd", "psu", "fan")
        );
        private static final Map<Integer, List<String>> PREINSTALLED =
            Map.of(2, List.of("motherboard"), 5, List.of());
        private final int level;
        private final List<String> required;
        private final Map<String, Part> tray;
        private final Map<String, String> filled = new LinkedHashMap<>();
        private final Set<String> installed = new LinkedHashSet<>();
        private int mistakes;
        private boolean flawlessBonusClaimed;

        private Assembly(int level) {
            this.level = level;
            required = REQUIRED.get(level);
            tray = createTray(level);
            PREINSTALLED.get(level).forEach(slot -> filled.put(slot, "(pre-installed)"));
        }

        public Map<String, Part> tray() { return Map.copyOf(tray); }
        public Map<String, String> filledSlots() { return Map.copyOf(filled); }
        public List<String> requiredSlots() { return required; }
        public List<String> remainingSlots() {
            return required.stream().filter(slot -> !filled.containsKey(slot)).toList();
        }
        public int mistakes() { return mistakes; }
        public boolean complete() { return required.stream().allMatch(filled::containsKey); }
        public boolean flawless() { return complete() && mistakes == 0; }
        private boolean claimFlawlessBonus() {
            if (!flawless() || flawlessBonusClaimed) {
                return false;
            }
            flawlessBonusClaimed = true;
            return true;
        }

        public InstallResult install(String partId, String slot) {
            Part part = tray.get(partId);
            if (part == null) {
                throw new IllegalArgumentException("Unknown component in this parts tray: " + partId);
            }
            if (!COMPONENTS.containsKey(slot)) {
                throw new IllegalArgumentException("Unknown motherboard slot: " + slot);
            }
            String name = COMPONENTS.get(part.componentId()).name();
            if (installed.contains(partId)) {
                return result(false, "already", 0, "The " + name + " is already installed.", false);
            }
            if (filled.containsKey(slot)) {
                return result(false, "occupied", 0,
                    "The " + COMPONENTS.get(slot).shortName() + " slot is already filled.", false);
            }
            if (!part.componentId().equals(slot)) {
                return result(false, "wrong_slot", -INCORRECT_PENALTY,
                    name + " does not go in the " + COMPONENTS.get(slot).shortName() + " slot. "
                        + COMPONENTS.get(part.componentId()).function(), true);
            }
            if (!slot.equals("motherboard") && !filled.containsKey("motherboard")) {
                return result(false, "needs_board", -INCORRECT_PENALTY,
                    "Install the motherboard first: every other component connects to it.", true);
            }
            if (!part.compatible()) {
                return result(false, "incompatible", -INCORRECT_PENALTY,
                    "Incompatible (" + part.specification() + "): " + part.incompatibilityReason(), true);
            }
            filled.put(slot, partId);
            installed.add(partId);
            return result(true, "ok", INSTALL_POINTS,
                name + " installed. " + COMPONENTS.get(slot).function(), false);
        }

        public String hint() {
            if (!filled.containsKey("motherboard")) {
                return "Start with the motherboard: it connects everything else.";
            }
            String next = remainingSlots().get(0);
            String suggestion = switch (next) {
                case "cpu" -> "the CPU with an AM5 socket";
                case "ram" -> "the RAM that is DDR5";
                case "gpu" -> "the graphics card (PCIe slot)";
                case "ssd" -> "the SSD (M.2 slot)";
                case "psu" -> "the power supply";
                case "fan" -> "the cooling fan";
                default -> COMPONENTS.get(next).name();
            };
            return "Next, install " + suggestion + ".";
        }

        private InstallResult result(boolean success, String code, int points, String message, boolean countMistake) {
            if (countMistake) {
                mistakes++;
            }
            return new InstallResult(success, code, points, message, mistakes, complete(), flawless());
        }

        private static Map<String, Part> createTray(int level) {
            Map<String, Part> parts = new LinkedHashMap<>();
            if (level == 2) {
                addPart(parts, "cpu_am5", "cpu", "CPU", "AM5", true, "");
                addPart(parts, "ram_ddr5", "ram", "RAM", "DDR5", true, "");
                addPart(parts, "gpu", "gpu", "Graphics Card", "PCIe", true, "");
                addPart(parts, "ssd", "ssd", "SSD", "M.2", true, "");
            } else {
                addPart(parts, "board", "motherboard", "Motherboard", "AM5 / DDR5", true, "");
                addPart(parts, "cpu_lga", "cpu", "CPU", "LGA1700", false,
                    "This CPU uses an LGA1700 socket, but the motherboard has an AM5 socket.");
                addPart(parts, "cpu_am5", "cpu", "CPU", "AM5", true, "");
                addPart(parts, "ram_ddr4", "ram", "RAM", "DDR4", false,
                    "DDR4 memory has a different notch and electrical design from the DDR5 slots.");
                addPart(parts, "ram_ddr5", "ram", "RAM", "DDR5", true, "");
                addPart(parts, "gpu", "gpu", "Graphics Card", "PCIe", true, "");
                addPart(parts, "ssd", "ssd", "SSD", "M.2", true, "");
                addPart(parts, "psu", "psu", "Power Supply", "ATX", true, "");
                addPart(parts, "fan", "fan", "Cooling Fan", "120 mm", true, "");
            }
            return Map.copyOf(parts);
        }

        private static void addPart(Map<String, Part> parts, String id, String component, String label,
                                    String specification, boolean compatible, String reason) {
            parts.put(id, new Part(id, component, label, specification, compatible, reason));
        }
    }

    private static String lowerFirst(String text) {
        return text.isEmpty() ? text : Character.toLowerCase(text.charAt(0)) + text.substring(1);
    }
}

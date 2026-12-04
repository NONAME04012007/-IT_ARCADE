import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;
import java.util.Set;

public final class PacketDeliveryGame extends QuizArcadeGame {
    public enum LinkState {
        UP,
        WARNING,
        DOWN
    }

    public record NetworkNode(String id, String kind, String ip, double x, double y) {}

    public record NetworkEdge(String a, String b, int cost, boolean congested, boolean flaky) {
        public int effectiveCost() {
            return cost * (congested ? 2 : 1);
        }

        public String other(String node) {
            if (a.equals(node)) {
                return b;
            }
            if (b.equals(node)) {
                return a;
            }
            throw new IllegalArgumentException(node + " is not on this link.");
        }
    }

    public record Route(int cost, List<String> nodes) {
        public Route {
            nodes = List.copyOf(nodes);
        }
    }

    public record ActionResult(boolean correct, boolean taskAdvanced, String explanation) {}

    private record Task(String type, String target, String destination) {}

    private record QueueItem(String node, int cost) {}

    private static final Map<String, String> DEVICE_INFO = Map.of(
        "client", "A client requests services and data from servers.",
        "server", "A server provides services and data to clients.",
        "router", "A router forwards packets between networks using IP addresses.",
        "switch", "A switch forwards frames inside a local network using MAC addresses.",
        "ap", "An access point lets wireless devices join the wired network."
    );
    private static final Map<Integer, List<Task>> TASKS = createTasks();
    private static final double[] PACKET_TIME_MULTIPLIER = {1.3, 1.0, 0.8};
    private static final double FAILURE_PERIOD = 18.0;
    private static final double FAILURE_WARNING = 2.0;
    private static final int MAX_LOST_PACKETS = 3;
    private static final double ROUTER_SPEED = 6.0;

    private final Map<String, NetworkNode> nodes = new HashMap<>();
    private final List<NetworkEdge> edges = new ArrayList<>();
    private final Map<String, List<NetworkEdge>> adjacency = new HashMap<>();
    private final Map<Integer, Double> failureOffsets = new HashMap<>();
    private List<Task> tasks = List.of();
    private Map<Integer, String> switchTable = Map.of();
    private String switchDestination = "";
    private String switchAnswer = "";
    private int levelNumber;
    private int difficultyNumber;
    private int taskIndex;
    private int wrongAnswers;
    private int lostPackets;
    private int deliveredPackets;
    private int routeMistakes;
    private int score;
    private double elapsed;
    private double packetTimer;
    private double timeLimit;
    private double routeCost;
    private boolean carrying;
    private boolean missionComplete;
    private boolean missionFailed;
    private String routerNode;
    private String movingFrom;
    private String movingTo;
    private NetworkEdge movingEdge;
    private double edgeProgress;
    private Route optimalRoute = new Route(0, List.of());

    public PacketDeliveryGame() {
        super(GameCatalog.get("packet_delivery"));
    }

    @Override
    protected void resetGameMode() {
        levelNumber = level;
        difficultyNumber = difficulty;
        taskIndex = 0;
        wrongAnswers = 0;
        lostPackets = 0;
        deliveredPackets = 0;
        routeMistakes = 0;
        score = 0;
        elapsed = 0;
        packetTimer = 0;
        timeLimit = 0;
        routeCost = 0;
        carrying = false;
        missionComplete = false;
        missionFailed = false;
        movingFrom = null;
        movingTo = null;
        movingEdge = null;
        edgeProgress = 0;
        nodes.clear();
        edges.clear();
        adjacency.clear();
        failureOffsets.clear();
        buildNetwork(level);
        tasks = TASKS.get(level);
        Task firstDelivery = tasks.stream().filter(task -> task.type().equals("deliver"))
            .findFirst().orElseThrow();
        routerNode = firstDelivery.target();
        enterTask();
    }

    public int missionTaskIndex() {
        return taskIndex;
    }

    public int missionTaskCount() {
        return tasks.size();
    }

    public String missionTaskType() {
        Task task = currentTask();
        return task == null ? "complete" : task.type();
    }

    public String missionTarget() {
        Task task = currentTask();
        return task == null ? "" : task.target();
    }

    public String missionDestination() {
        Task task = currentTask();
        return task == null ? "" : task.destination();
    }

    public boolean missionComplete() {
        return missionComplete;
    }

    public boolean missionFailed() {
        return missionFailed;
    }

    public boolean carryingPacket() {
        return carrying;
    }

    public String routerNode() {
        return routerNode;
    }

    public boolean routerMoving() {
        return movingEdge != null;
    }

    public double edgeProgress() {
        return edgeProgress;
    }

    public double packetTimeRemaining() {
        return carrying ? Math.max(0, packetTimer) : 0;
    }

    public double routeCost() {
        return routeCost;
    }

    public int lostPackets() {
        return lostPackets;
    }

    public int deliveredPackets() {
        return deliveredPackets;
    }

    public int routeMistakes() {
        return routeMistakes;
    }

    public int missionScore() {
        return score;
    }

    public Map<String, NetworkNode> networkNodes() {
        return Map.copyOf(nodes);
    }

    public List<NetworkEdge> networkEdges() {
        return List.copyOf(edges);
    }

    public NetworkNode node(String id) {
        NetworkNode node = nodes.get(id);
        if (node == null) {
            throw new IllegalArgumentException("Unknown network node: " + id);
        }
        return node;
    }

    public Route shortestRoute(String source, String destination) {
        requireNode(source);
        requireNode(destination);
        Map<String, Integer> distance = new HashMap<>();
        Map<String, String> previous = new HashMap<>();
        PriorityQueue<QueueItem> pending = new PriorityQueue<>(Comparator.comparingInt(QueueItem::cost));
        distance.put(source, 0);
        pending.add(new QueueItem(source, 0));
        while (!pending.isEmpty()) {
            QueueItem current = pending.remove();
            if (current.cost() != distance.getOrDefault(current.node(), Integer.MAX_VALUE)) {
                continue;
            }
            if (current.node().equals(destination)) {
                break;
            }
            for (NetworkEdge edge : adjacency.get(current.node())) {
                String next = edge.other(current.node());
                int candidate = current.cost() + edge.effectiveCost();
                if (candidate < distance.getOrDefault(next, Integer.MAX_VALUE)) {
                    distance.put(next, candidate);
                    previous.put(next, current.node());
                    pending.add(new QueueItem(next, candidate));
                }
            }
        }
        if (!distance.containsKey(destination)) {
            return new Route(-1, List.of());
        }
        List<String> route = new ArrayList<>();
        for (String at = destination; at != null; at = previous.get(at)) {
            route.add(at);
            if (at.equals(source)) {
                break;
            }
        }
        java.util.Collections.reverse(route);
        return new Route(distance.get(destination), route);
    }

    public LinkState linkState(String nodeA, String nodeB) {
        NetworkEdge edge = edgeBetween(nodeA, nodeB);
        if (edge == null) {
            throw new IllegalArgumentException("There is no direct link between those nodes.");
        }
        if (!edge.flaky()) {
            return LinkState.UP;
        }
        double offset = failureOffsets.getOrDefault(edges.indexOf(edge), 0.0);
        double phase = (elapsed + offset) % FAILURE_PERIOD;
        double downLength = new double[] {3.5, 5.0, 6.5}[difficultyNumber];
        if (phase < FAILURE_PERIOD - downLength - FAILURE_WARNING) {
            return LinkState.UP;
        }
        return phase < FAILURE_PERIOD - downLength ? LinkState.WARNING : LinkState.DOWN;
    }

    public ActionResult identifyDevice(String nodeId) {
        Task task = currentTask();
        if (task == null || !task.type().equals("identify")) {
            return null;
        }
        NetworkNode selected = node(nodeId);
        String expectedKind = task.target();
        boolean correct = selected.kind().equals(expectedKind);
        boolean advanced = false;
        String explanation = DEVICE_INFO.get(selected.kind());
        if (correct) {
            score += 50;
            advanced = advanceTask();
            explanation = "Correct. " + DEVICE_INFO.get(expectedKind);
        } else {
            wrongAnswers++;
            explanation += wrongAnswers >= 2
                ? " The target was the " + expectedKind + "."
                : " Try another device.";
            if (wrongAnswers >= 2) {
                advanced = advanceTask();
            }
        }
        return new ActionResult(correct, advanced, explanation);
    }

    public ActionResult answerSwitchFrame(String choice) {
        Task task = currentTask();
        if (task == null || !task.type().equals("switch")) {
            return null;
        }
        boolean correct = choice != null && choice.equalsIgnoreCase(switchAnswer);
        boolean advanced = false;
        if (correct) {
            score += 50;
            advanced = advanceTask();
        } else {
            wrongAnswers++;
            if (wrongAnswers >= 2) {
                advanced = advanceTask();
            }
        }
        return new ActionResult(correct, advanced,
            correct ? switchExplanation() : "Look up the destination MAC in the forwarding table.");
    }

    public Map<Integer, String> switchTable() {
        return switchTable;
    }

    public String switchDestinationMac() {
        return switchDestination;
    }

    public String switchExpectedAnswer() {
        return switchAnswer;
    }

    public String moveTo(String nextNode) {
        Task task = currentTask();
        if (missionComplete || missionFailed || task == null || !task.type().equals("deliver")) {
            return "The current task does not accept router movement.";
        }
        if (movingEdge != null) {
            return "Finish the current link before choosing another.";
        }
        NetworkEdge edge = edgeBetween(routerNode, nextNode);
        if (edge == null) {
            return "There is no direct link to " + nextNode + ".";
        }
        if (linkState(routerNode, nextNode) == LinkState.DOWN) {
            if (carrying) {
                routeMistakes++;
                score -= 20;
            }
            return "That link is temporarily down.";
        }
        movingFrom = routerNode;
        movingTo = nextNode;
        movingEdge = edge;
        edgeProgress = 0;
        return "Router moving to " + nextNode + ".";
    }

    public String steer(double dx, double dy) {
        if (!Double.isFinite(dx) || !Double.isFinite(dy)) {
            throw new IllegalArgumentException("Direction must be finite.");
        }
        if (dx == 0 && dy == 0) {
            return "No direction selected.";
        }
        if (movingEdge != null) {
            NetworkNode from = nodes.get(movingFrom);
            NetworkNode to = nodes.get(movingTo);
            double vx = to.x() - from.x();
            double vy = to.y() - from.y();
            if (vx * dx + vy * dy < 0) {
                String oldFrom = movingFrom;
                movingFrom = movingTo;
                movingTo = oldFrom;
                edgeProgress = 1 - edgeProgress;
            }
            return "Router steering updated.";
        }
        NetworkNode current = node(routerNode);
        NetworkEdge best = null;
        double bestAlignment = 0.5;
        for (NetworkEdge edge : adjacency.get(routerNode)) {
            NetworkNode other = node(edge.other(routerNode));
            double vx = other.x() - current.x();
            double vy = other.y() - current.y();
            double alignment = (vx * dx + vy * dy)
                / (Math.hypot(vx, vy) * Math.hypot(dx, dy));
            if (alignment > bestAlignment) {
                best = edge;
                bestAlignment = alignment;
            }
        }
        return best == null ? "No link in that direction." : moveTo(best.other(routerNode));
    }

    public void tick(double seconds) {
        if (!Double.isFinite(seconds) || seconds < 0) {
            throw new IllegalArgumentException("Elapsed time must be finite and non-negative.");
        }
        if (missionComplete || missionFailed || seconds == 0) {
            return;
        }
        elapsed += seconds;
        if (carrying) {
            packetTimer -= seconds;
            if (packetTimer <= 0) {
                lostPackets++;
                score -= 30;
                carrying = false;
                if (lostPackets >= MAX_LOST_PACKETS) {
                    missionFailed = true;
                    return;
                }
                advanceTask();
                return;
            }
        }
        if (movingEdge == null) {
            return;
        }
        double physicalLength = distance(nodes.get(movingFrom), nodes.get(movingTo));
        double speed = ROUTER_SPEED * (movingEdge.congested() ? 0.5 : 1.0);
        edgeProgress += speed * seconds / physicalLength;
        if (edgeProgress < 1) {
            return;
        }
        NetworkEdge completedEdge = movingEdge;
        routerNode = movingTo;
        movingFrom = null;
        movingTo = null;
        movingEdge = null;
        edgeProgress = 0;
        Task task = currentTask();
        if (task == null || !task.type().equals("deliver")) {
            return;
        }
        if (carrying) {
            routeCost += completedEdge.effectiveCost();
            if (routerNode.equals(task.destination())) {
                boolean shortest = routeCost == optimalRoute.cost();
                deliveredPackets++;
                score += 100 + (shortest ? 50 : 0);
                advanceTask();
            }
        } else if (routerNode.equals(task.target())) {
            pickupPacket(task);
        }
    }

    private void pickupPacket(Task task) {
        carrying = true;
        routeCost = 0;
        packetTimer = timeLimit;
    }

    private Task currentTask() {
        return taskIndex >= tasks.size() || missionComplete || missionFailed
            ? null : tasks.get(taskIndex);
    }

    private boolean advanceTask() {
        taskIndex++;
        carrying = false;
        wrongAnswers = 0;
        routeCost = 0;
        if (taskIndex >= tasks.size()) {
            missionComplete = true;
            return true;
        }
        enterTask();
        return false;
    }

    private void enterTask() {
        Task task = currentTask();
        switchTable = Map.of();
        switchDestination = "";
        switchAnswer = "";
        if (task == null) {
            return;
        }
        if (task.type().equals("switch")) {
            int puzzleNumber = taskIndex % 4;
            switchTable = Map.of(
                1, "AA:BB:CC:00:00:11",
                2, "AA:BB:CC:00:00:22",
                3, "AA:BB:CC:00:00:33",
                4, "AA:BB:CC:00:00:44"
            );
            if (puzzleNumber == 3) {
                switchDestination = "AA:BB:CC:00:09:FF";
                switchAnswer = "flood";
            } else {
                int port = puzzleNumber + 1;
                switchDestination = switchTable.get(port);
                switchAnswer = Integer.toString(port);
            }
        } else if (task.type().equals("deliver")) {
            optimalRoute = shortestRoute(task.target(), task.destination());
            double length = routeLength(optimalRoute.nodes());
            timeLimit = (length / ROUTER_SPEED * 2.4 + 10) * PACKET_TIME_MULTIPLIER[difficultyNumber];
            if (movingEdge == null && routerNode.equals(task.target())) {
                pickupPacket(task);
            }
        }
    }

    private String switchExplanation() {
        return switchAnswer.equals("flood")
            ? "The destination MAC is unknown, so the switch floods the frame on other ports."
            : "The switch looks up the destination MAC and forwards only through port " + switchAnswer + ".";
    }

    private NetworkEdge edgeBetween(String a, String b) {
        List<NetworkEdge> from = adjacency.get(a);
        if (from == null) {
            return null;
        }
        for (NetworkEdge edge : from) {
            if (edge.other(a).equals(b)) {
                return edge;
            }
        }
        return null;
    }

    private void requireNode(String id) {
        if (!nodes.containsKey(id)) {
            throw new IllegalArgumentException("Unknown network node: " + id);
        }
    }

    private static double distance(NetworkNode a, NetworkNode b) {
        return Math.hypot(a.x() - b.x(), a.y() - b.y());
    }

    private double routeLength(List<String> route) {
        double length = 0;
        for (int i = 1; i < route.size(); i++) {
            length += distance(node(route.get(i - 1)), node(route.get(i)));
        }
        return length;
    }

    private void buildNetwork(int selectedLevel) {
        switch (selectedLevel) {
            case 1 -> {
                addNode("SW", "switch", "", 0, 0);
                addNode("PC1", "client", "192.168.1.10", -2, -1);
                addNode("PC2", "client", "192.168.1.11", -2, 1);
                addNode("SRV", "server", "192.168.1.50", 2, 0);
                addNode("AP", "ap", "192.168.1.20", 0, -2);
                addEdge("PC1", "SW", 2);
                addEdge("PC2", "SW", 2);
                addEdge("SRV", "SW", 1);
                addEdge("AP", "SW", 2);
                addEdge("PC1", "PC2", 2);
            }
            case 2 -> {
                addNode("C1", "client", "10.0.1.10", -4, 0);
                addNode("SW1", "switch", "", -2.5, 0);
                addNode("R1", "router", "10.0.0.1", -1, -1.5);
                addNode("R2", "router", "10.0.0.2", -1, 1.5);
                addNode("R3", "router", "10.0.0.3", 1, 0);
                addNode("SW2", "switch", "", 2.5, 0);
                addNode("S1", "server", "10.0.2.50", 4, 0);
                addEdge("C1", "SW1", 1);
                addEdge("SW1", "R1", 2);
                addEdge("SW1", "R2", 2);
                addEdge("R1", "R3", 2, true, false);
                addEdge("R2", "R3", 4);
                addEdge("R1", "SW2", 5);
                addEdge("R3", "SW2", 1);
                addEdge("SW2", "S1", 1);
                addEdge("R2", "SW2", 4);
            }
            case 3 -> {
                addNode("CORE", "switch", "", 0, 0);
                addNode("SA", "switch", "", -2.5, -1.5);
                addNode("SB", "switch", "", -2.5, 1.5);
                addNode("SC", "switch", "", 2.5, 0);
                addNode("H1", "client", "192.168.5.11", -4.5, -2.5);
                addNode("H2", "client", "192.168.5.12", -4.5, -0.5);
                addNode("H3", "client", "192.168.5.13", -4.5, 0.5);
                addNode("H4", "client", "192.168.5.14", -4.5, 2.5);
                addNode("H5", "client", "192.168.5.15", 4.5, -1);
                addNode("H6", "server", "192.168.5.60", 4.5, 1);
                addEdge("SA", "CORE", 1);
                addEdge("SB", "CORE", 1);
                addEdge("SC", "CORE", 1);
                addEdge("H1", "SA", 1);
                addEdge("H2", "SA", 1);
                addEdge("H3", "SB", 1);
                addEdge("H4", "SB", 1);
                addEdge("H5", "SC", 1);
                addEdge("H6", "SC", 1);
                addEdge("SA", "SB", 3);
            }
            case 4 -> {
                addNode("HQ", "client", "172.16.1.10", -6, 0);
                addNode("RA", "router", "", -4, -2);
                addNode("RB", "router", "", -4, 2);
                addNode("ISP1", "router", "", -1, -3);
                addNode("ISP2", "router", "", -1, 0);
                addNode("ISP3", "router", "", -1, 3);
                addNode("RC", "router", "", 2, -2);
                addNode("RD", "router", "", 2, 2);
                addNode("DC", "server", "172.16.9.50", 5, 0);
                addEdge("HQ", "RA", 1);
                addEdge("HQ", "RB", 1);
                addEdge("RA", "ISP1", 2);
                addEdge("RA", "ISP2", 3, false, true);
                addEdge("RB", "ISP2", 2);
                addEdge("RB", "ISP3", 2);
                addEdge("ISP1", "RC", 3);
                addEdge("ISP2", "RC", 2, false, true);
                addEdge("ISP2", "RD", 2, true, false);
                addEdge("ISP3", "RD", 3);
                addEdge("RC", "DC", 2);
                addEdge("RD", "DC", 2);
                addEdge("ISP1", "ISP2", 1);
            }
            case 5 -> {
                addNode("PCa", "client", "10.1.0.10", -7, 0);
                addNode("SWa", "switch", "", -5.5, 0);
                addNode("Ra", "router", "10.1.0.1", -4, 0);
                addNode("B1", "router", "", -1.5, -2.5);
                addNode("B2", "router", "", -1.5, 2.5);
                addNode("B3", "router", "", 1.5, -2.5);
                addNode("B4", "router", "", 1.5, 2.5);
                addNode("Rb", "router", "10.2.0.1", 4, 0);
                addNode("SWb", "switch", "", 5.5, 0);
                addNode("SRVb", "server", "10.2.0.50", 7, 0);
                addEdge("PCa", "SWa", 1);
                addEdge("SWa", "Ra", 1);
                addEdge("Ra", "B1", 2);
                addEdge("Ra", "B2", 2);
                addEdge("B1", "B2", 2);
                addEdge("B1", "B3", 2, false, true);
                addEdge("B2", "B4", 2, false, true);
                addEdge("B3", "B4", 2);
                addEdge("B3", "Rb", 2);
                addEdge("B4", "Rb", 2, true, false);
                addEdge("Rb", "SWb", 1);
                addEdge("SWb", "SRVb", 1);
                addEdge("B1", "B4", 5);
            }
            default -> throw new IllegalArgumentException("Level must be between 1 and 5.");
        }
    }

    private void addNode(String id, String kind, String ip, double x, double y) {
        nodes.put(id, new NetworkNode(id, kind, ip, x * 6, y * 6));
        adjacency.put(id, new ArrayList<>());
    }

    private void addEdge(String a, String b, int cost) {
        addEdge(a, b, cost, false, false);
    }

    private void addEdge(String a, String b, int cost, boolean congested, boolean flaky) {
        NetworkEdge edge = new NetworkEdge(a, b, cost, congested, flaky);
        int index = edges.size();
        edges.add(edge);
        adjacency.get(a).add(edge);
        adjacency.get(b).add(edge);
        if (flaky) {
            failureOffsets.put(index, ((index * 7.0) % FAILURE_PERIOD));
        }
    }

    private static Map<Integer, List<Task>> createTasks() {
        Map<Integer, List<Task>> result = new HashMap<>();
        result.put(1, List.of(
            new Task("identify", "switch", ""),
            new Task("identify", "server", ""),
            new Task("identify", "ap", ""),
            new Task("deliver", "PC1", "SRV"),
            new Task("deliver", "PC2", "AP"),
            new Task("deliver", "AP", "PC1")
        ));
        result.put(2, List.of(
            new Task("deliver", "C1", "S1"),
            new Task("deliver", "S1", "C1"),
            new Task("deliver", "C1", "S1")
        ));
        result.put(3, List.of(
            new Task("switch", "", ""),
            new Task("switch", "", ""),
            new Task("switch", "", ""),
            new Task("deliver", "H1", "H5"),
            new Task("deliver", "H4", "H2")
        ));
        result.put(4, List.of(
            new Task("identify", "router", ""),
            new Task("deliver", "HQ", "DC"),
            new Task("deliver", "DC", "HQ"),
            new Task("identify", "server", ""),
            new Task("deliver", "HQ", "DC")
        ));
        result.put(5, List.of(
            new Task("deliver", "PCa", "SRVb"),
            new Task("deliver", "SRVb", "PCa"),
            new Task("switch", "", ""),
            new Task("deliver", "PCa", "SRVb"),
            new Task("deliver", "SRVb", "PCa")
        ));
        return Map.copyOf(result);
    }
}

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public final class GameCatalog {
    private static final Map<String, GameDefinition> GAMES = build();

    private GameCatalog() {}

    public static List<GameDefinition> all() {
        return List.copyOf(GAMES.values());
    }

    public static GameDefinition get(String id) {
        GameDefinition game = GAMES.get(id);
        if (game == null) {
            throw new IllegalArgumentException("Unknown arcade game: " + id);
        }
        return game;
    }

    private static Map<String, GameDefinition> build() {
        Map<String, GameDefinition> games = new LinkedHashMap<>();
        add(games, game("bug_hunter", 1, "BUG HUNTER", "THE DIGITAL INFECTION",
            "Software Development and Debugging", "#3b82f6",
            "The ZERO-DAY GLITCH corrupted CYBERCORE. Guide PATCH-07 through infected sectors, capture glitch bugs, and discover why the abandoned NULL repair program now creates errors.",
            "Capture the bugs, protect CyberCore, and learn how developers find, isolate, and fix software defects.",
            "Choose a bug to capture. Read each diagnostic and select the best debugging action. ESC returns to the arcade.",
            "Correct diagnosis earns points. Review logs, reproduce errors, and test the fix before calling a bug resolved.",
            "CYBERCORE RESTORED. Even software built to find bugs needs testing.",
            new String[]{"The Digital City", "The Motherboard District", "The Server Vault", "The Corrupted Core", "Final System Restoration"},
            new String[]{
                "A bug is a mistake in software. Finding defects early is cheaper than fixing them after release.",
                "Debugging reproduces a problem, isolates its cause, fixes it, and checks for regression.",
                "Logs and error messages provide evidence. Several small clues can reveal a hidden failure.",
                "Maintenance and regression tests matter whenever the operating environment changes.",
                "Automated tests, review, and monitoring catch defects before users are affected."
            },
            new int[]{120, 180, 240, 270, 300},
            List.of(
                q("A program crashes only when a user opens a particular screen. What should you do first?",
                    "Reproduce the steps and inspect the error log", "Delete the whole project", "Ignore it until release", 0,
                    "A repeatable case and a useful log help narrow the cause."),
                q("What does a stack trace usually help you find?",
                    "The call path and line where an error occurred", "The user's password", "The screen resolution", 0,
                    "A stack trace records the calls leading to an exception."),
                q("A performance defect appears only with many users. Which tool helps locate the slow code?",
                    "A profiler", "A wallpaper editor", "A file renamer", 0,
                    "Profiling measures where a program spends its time."),
                q("What is regression testing?",
                    "Retesting existing behavior after a change", "Changing a user's account name", "Deleting old tests", 0,
                    "Regression tests ensure a fix did not break previously working behavior."),
                q("Why is code review useful?",
                    "Another person may notice a defect the author missed", "It replaces all testing", "It makes code run without a compiler", 0,
                    "Independent review provides another perspective on subtle defects.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("phishing_detective", 2, "PHISHING DETECTIVE", "THE INBOX MYSTERY",
            "Cybersecurity and Email Security", "#ff4d5e",
            "NOVA TECH reports suspicious mail. Help Detective Byte and Agent Lexi inspect messages and expose OPERATION PHANTOM INBOX without opening any links or attachments.",
            "Judge each fictional message using its sender, request, context, and true link destination.",
            "Read the email case and choose PHISHING or LEGITIMATE. Every address uses a reserved fictional domain.",
            "A single clue may not prove fraud. Consider the full context; never share passwords or verification codes.",
            "OPERATION PHANTOM INBOX EXPOSED. Reporting suspicious mail protects everyone.",
            new String[]{"The First Report", "The Fake Delivery", "The Corporate Imposter", "The Phantom Campaign", "Final Investigation"},
            new String[]{
                "Urgency, unusual requests, and mismatched sender domains are warning signs.",
                "Compare a link's real destination with its displayed text.",
                "Social engineering abuses trust and authority to pressure a target.",
                "A familiar sender can be compromised; inspect links and attachments too.",
                "Look for repeated infrastructure and report suspicious messages."
            },
            new int[]{150, 150, 150, 200, 220},
            List.of(
                q("“Your account closes in 24 hours. Reply with your password.” The sender is unknown. This is:",
                    "Phishing", "Legitimate", 0, "Threats and password requests are clear phishing indicators."),
                q("A coworker on the company's known domain sends a routine meeting update and asks for no secrets. This is:",
                    "Legitimate", "Phishing", 0, "Expected context, a matching domain, and no risky request support legitimacy."),
                q("Displayed link says nova-tech.example, but the actual destination ends in phantom-relay.test. This is:",
                    "Phishing", "Legitimate", 0, "The real domain matters; displayed link text can be deceptive."),
                q("A message asks you to read back a six-digit login code. You should:",
                    "Never share it; report the request", "Send it if the sender claims to be IT", 0,
                    "Verification codes are secrets and should never be shared."),
                q("Which clue is the most reliable way to evaluate a suspicious web link?",
                    "Check the actual destination domain", "Trust the logo", "Assume HTTPS guarantees the sender is genuine", 0,
                    "HTTPS encrypts a connection but does not prove a site is trustworthy.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("hardware_hero", 3, "HARDWARE HERO", "THE MISSION TO REBUILD TECH CITY",
            "Computer Hardware and Architecture", "#34d399",
            "A power surge damaged TECH CITY. Work with Professor Circuit and Spark to identify components, match their jobs, and rebuild the central workstation.",
            "Identify computer parts and explain how their functions fit together.",
            "Choose the component that matches the prompt. ESC returns to the arcade.",
            "The motherboard connects components. CPU sockets and memory generations must be compatible.",
            "TECH CITY RESTORED. Every component has its place.",
            new String[]{"The Component Lab", "The Motherboard Workshop", "The Processing Center", "The Storage Facility", "The Master Build"},
            new String[]{
                "A computer uses a CPU, memory, storage, motherboard, power supply, and other parts.",
                "The motherboard connects components and provides compatible sockets and slots.",
                "The CPU executes instructions; RAM temporarily holds active program data.",
                "Persistent storage keeps files when the power is off. RAM is volatile.",
                "CPU sockets, memory generations, power, and connectors must be compatible."
            },
            new int[]{120, 150, 120, 120, 240},
            List.of(
                q("Which component executes program instructions?",
                    "CPU", "SSD", "Power supply", 0, "The CPU processes instructions and data."),
                q("Which component temporarily holds data used by running programs?",
                    "RAM", "HDD", "GPU", 0, "RAM is fast temporary memory and is volatile."),
                q("Which component connects the computer's internal parts?",
                    "Motherboard", "Mouse", "Monitor", 0, "The motherboard provides the main connections between components."),
                q("Which component keeps files when power is turned off?",
                    "SSD or HDD", "RAM", "CPU cache only", 0, "Persistent storage retains data without power."),
                q("Why must the CPU and motherboard be compatible?",
                    "The socket and electrical design must match", "The monitor must have the same color", "The case must be wireless", 0,
                    "A processor must match the motherboard socket and supported platform.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("digital_shield", 4, "DIGITAL SHIELD", "THE LAST LINE OF DEFENSE",
            "Cybersecurity and Network Protection", "#22d3ee",
            "Defend a fictional city network with Guardian-X. Place layered protections, inspect traffic, and keep the server nodes online.",
            "Select appropriate network protections and make safe decisions about suspicious traffic.",
            "Choose the best defense for each fictional network scenario. ESC returns to the arcade.",
            "Use specific least-privilege rules and multiple defensive layers. Threats are simulated.",
            "NETWORK RESTORED. Layered defenses kept the city connected.",
            new String[]{"The Security Gateway", "The Firewall District", "The Server Defense", "The Advanced Threat", "The Final Defense"},
            new String[]{
                "A firewall inspects traffic and enforces network rules.",
                "Good firewall rules are specific and follow least privilege.",
                "Access control limits which users and systems may reach a resource.",
                "Monitoring helps detect attempts that other controls may miss.",
                "Security requires ongoing monitoring, response, and configuration updates."
            },
            new int[]{240, 300, 360, 420, 480},
            List.of(
                q("A firewall's primary job is to:",
                    "Apply rules to network traffic", "Repair a broken CPU", "Store photos", 0,
                    "Firewalls allow, block, or flag traffic according to configured rules."),
                q("What does least privilege mean?",
                    "Give only the access needed for a task", "Give everyone administrator access", "Disable all logging", 0,
                    "Least privilege limits the potential impact of mistakes and compromise."),
                q("Which control helps identify unusual login attempts over time?",
                    "Monitoring and logging", "A larger monitor", "A keyboard shortcut", 0,
                    "Monitoring records events so suspicious patterns can be investigated."),
                q("What is defense in depth?",
                    "Using multiple complementary security controls", "Using only one firewall rule", "Turning off the network", 0,
                    "Layered controls reduce reliance on one control."),
                q("A new connection is unexpected and requests broad access. The safest first decision is:",
                    "Block or flag it for review", "Allow it automatically", "Share a password with it", 0,
                    "Unverified access should be denied or investigated.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("password_master", 5, "PASSWORD MASTER", "THE VAULT OF DIGITAL SECRETS",
            "Information Security and Authentication", "#fbbf24",
            "A corrupted security system locked the INFINITY VAULT. Work with Keymaster Aria to solve password and authentication challenges. Never enter a real password.",
            "Apply safe password, passkey, and multi-factor authentication practices.",
            "Choose the strongest safe answer. All examples are fictional; never type your real password.",
            "Use unique long passwords, a password manager, and multi-factor authentication.",
            "The Infinity Vault opens. You know how real accounts are protected.",
            new String[]{"The Entry Gate", "The Symbol Chamber", "The Logic Vault", "The Authentication Core", "The Infinity Vault"},
            new String[]{
                "Strong passwords are long and unpredictable, not personal or common words.",
                "Unique passwords prevent one breach from exposing all your accounts.",
                "Deduction narrows possibilities; short numeric PINs are easy to guess.",
                "A password manager and MFA add useful protection.",
                "Passkeys and security keys help resist phishing."
            },
            new int[]{150, 150, 200, 200, 300},
            List.of(
                q("Which is the strongest password habit?",
                    "Use a long, unique password for every account", "Reuse a short password everywhere", "Use your birthday", 0,
                    "Long, unique passwords reduce guessing and credential-stuffing risks."),
                q("What is a password manager for?",
                    "Create and store strong unique passwords", "Share your passwords publicly", "Disable account security", 0,
                    "A password manager securely keeps unique passwords so you do not have to memorize all of them."),
                q("What does multi-factor authentication add?",
                    "A second different proof of identity", "A second username", "A faster internet connection", 0,
                    "MFA combines different proof types, such as something known and something possessed."),
                q("A site says your password appeared in a breach. What should you do?",
                    "Change it on that site and anywhere it was reused", "Send it to support", "Ignore it", 0,
                    "Change exposed credentials and stop reusing them."),
                q("Which login method is generally most resistant to phishing?",
                    "A passkey or hardware security key", "A password in an email", "A shared one-time code", 0,
                    "Passkeys are bound to the legitimate website and resist credential phishing.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("packet_delivery", 6, "PACKET DELIVERY", "THE LIVING NETWORK",
            "Computer Networking", "#2dd4bf",
            "A routing failure scattered packets across Digital City. Become ROUTER-01, choose working routes, identify network devices, and restore delivery.",
            "Deliver every packet using sound routing and networking knowledge.",
            "Select the network device or route that best fits the question. ESC returns to the arcade.",
            "Routers connect networks; switches forward frames on a local network. Redundant paths improve resilience.",
            "Every packet arrives. The network is stable again.",
            new String[]{"The Local Network", "Router Junction", "Switch Station", "Network Maze", "The Global Backbone"},
            new String[]{
                "A switch connects devices on one local network.",
                "Routers choose paths between different networks.",
                "A switch learns which MAC address is reachable through each port.",
                "Redundant routes let traffic continue when one link fails.",
                "The internet is a network of networks joined by routers."
            },
            new int[]{120, 120, 150, 180, 240},
            List.of(
                q("Which device forwards frames between devices on a local network?",
                    "Switch", "Power supply", "Printer driver", 0, "Switches connect devices within a local network."),
                q("Which device routes traffic between separate networks?",
                    "Router", "RAM module", "Keyboard", 0, "Routers forward packets between networks."),
                q("What address does a basic Ethernet switch learn for its forwarding table?",
                    "MAC address", "Screen resolution", "Password length", 0,
                    "Switches learn source MAC addresses on their ports."),
                q("Why provide a backup network route?",
                    "Traffic can continue if one link fails", "It makes all passwords public", "It removes the need for routers", 0,
                    "Redundancy improves availability when a link is down."),
                q("What is the internet?",
                    "Many interconnected networks", "One giant local switch", "A computer's storage drive", 0,
                    "The internet is a global network of interconnected networks.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("java_debugger", 7, "JAVA DEBUGGER", "THE CODE REPAIR LAB",
            "Programming and Debugging", "#a855f7",
            "Programs are crashing in the Digital City software labs. Read compiler messages, reason about Java code, and repair the source.",
            "Find syntax, logic, and runtime errors and choose the correct Java fix.",
            "Read the short Java sample and select the fix. This educational build does not execute submitted code.",
            "Fix compile errors first, then runtime errors, then logic errors. Never run untrusted code outside a safe environment.",
            "Every program is repaired. You debug like a real developer.",
            new String[]{"Syntax Basics", "Logic Errors", "Variables and Types", "Methods and Arrays", "Final Debug"},
            new String[]{
                "Java is case-sensitive and each statement ends with a semicolon.",
                "Logic errors compile successfully but produce the wrong result.",
                "Types determine what values a variable can store.",
                "Methods organize reusable behavior; arrays use zero-based indexes.",
                "Debug in order: compiler errors, runtime errors, then logic errors."
            },
            new int[]{240, 300, 300, 360, 420},
            List.of(
                q("Fix: System.out.println(\"Ready\") gives a missing ';' compiler error.",
                    "Add a semicolon after the call", "Rename System to system", "Remove the parentheses", 0,
                    "Java statements end in semicolons."),
                q("A loop should print numbers 1 through 5, but uses i < 5. What boundary fix includes 5?",
                    "Use i <= 5", "Use i == 5", "Start at 6", 0,
                    "The strict less-than condition stops before five."),
                q("Why does `string name = \"Ada\";` fail in Java?",
                    "The type is `String` with a capital S", "Strings must contain only numbers", "Variables cannot have names", 0,
                    "Java's String class name is capitalized."),
                q("An array has 3 items. What is the last valid index?",
                    "2", "3", "4", 0, "Java arrays start at index zero."),
                q("The code compiles but displays the wrong total. What kind of defect is this?",
                    "A logic error", "A missing compiler", "A network outage", 0,
                    "Logic errors produce incorrect behavior even though compilation succeeds.")
            ), List.of(), GameDefinition.Mode.QUIZ));

        add(games, game("it_word_rain", 8, "IT WORD RAIN", "THE DATA STORM",
            "Information Technology and Typing Practice", "#22d3ee",
            "A data storm is raining IT terms toward the CyberCore server floor. Type each word before it lands and strengthen your technology vocabulary.",
            "Type the displayed IT term accurately before the simulated server timer expires.",
            "Type the displayed word and press ENTER. BACKSPACE edits. ESC returns to the arcade.",
            "Each correct word earns points. Words become more advanced across the five vocabulary levels.",
            "The storm has passed. You typed your way through the IT vocabulary.",
            new String[]{"Computer Basics", "Hardware Challenge", "Software and Programming", "Networking and Cybersecurity", "IT Expert Challenge"},
            new String[]{
                "Hardware is physical; software is the instructions a computer runs.",
                "The CPU processes instructions, RAM holds active data, and an SSD stores files persistently.",
                "A compiler translates source code; algorithms describe step-by-step solutions.",
                "Firewalls filter traffic; encryption protects data; phishing tricks people.",
                "Virtualization, containers, and load balancing support modern IT services."
            },
            new int[]{75, 90, 105, 120, 135},
            List.of(), List.of(
                "keyboard", "browser", "computer", "motherboard", "processor",
                "operating system", "solid state drive", "variable", "algorithm", "compiler",
                "authentication", "bandwidth", "firewall", "encryption", "vulnerability",
                "virtualization", "load balancer", "distributed system", "cybersecurity", "infrastructure"
            ), GameDefinition.Mode.TYPING));

        add(games, game("code_runner", 9, "CODE RUNNER", "THE RUN TO THE GATE",
            "Information Technology and Platform Adventure", "#34d399",
            "BYTE is an IT student racing through five CyberCore zones. Collect computer parts, jump over hazards, and reach each finish gate.",
            "Move BYTE through the 3D course, collect IT items, avoid hazards, and reach the glowing gate.",
            "A / LEFT and D / RIGHT move. SPACE jumps. Reach the gate. ESC returns to the arcade.",
            "Collect coins and computer parts for points. Avoid hazards and keep your lives.",
            "Certificate unlocked! BYTE crossed the Digital World.",
            new String[]{"IT Campus", "Hardware Factory", "Software City", "Cybersecurity Zone", "Digital World"},
            new String[]{
                "The CPU processes instructions; RAM holds active data; a USB drive keeps files.",
                "Hardware components must connect correctly to work together.",
                "Testing and debugging help developers find mistakes in software.",
                "Firewalls and careful habits help defend systems from malware.",
                "IT combines hardware, software, networks, and security."
            },
            new int[]{60, 75, 90, 105, 135},
            List.of(), List.of(), GameDefinition.Mode.RUNNER));
        return games;
    }

    private static void add(Map<String, GameDefinition> games, GameDefinition definition) {
        if (games.put(definition.id(), definition) != null) {
            throw new IllegalStateException("Duplicate game id.");
        }
    }

    private static GameDefinition game(String id, int number, String title, String subtitle,
                                       String category, String accent, String story, String objective,
                                       String controls, String rules, String ending,
                                       String[] levelNames, String[] lessons, int[] times,
                                       List<GameDefinition.Challenge> questions,
                                       List<String> typingWords, GameDefinition.Mode mode) {
        if (levelNames.length != 5 || lessons.length != 5 || times.length != 5) {
            throw new IllegalArgumentException("Each game needs five level descriptions.");
        }
        List<GameDefinition.LevelInfo> levels = new ArrayList<>();
        for (int i = 0; i < levelNames.length; i++) {
            levels.add(new GameDefinition.LevelInfo(levelNames[i],
                "E.V.A.: Complete the mission objective and restore the systems in " + levelNames[i] + ".",
                lessons[i], times[i]));
        }
        return new GameDefinition(id, number, title, subtitle, category, accent, story, objective,
            controls, rules, ending, levels, questions, typingWords, mode);
    }

    private static GameDefinition.Challenge q(String prompt, String first, String second,
                                               String third, int correct, String explanation) {
        return new GameDefinition.Challenge(prompt, List.of(first, second, third), correct, explanation);
    }

    private static GameDefinition.Challenge q(String prompt, String first, String second,
                                               int correct, String explanation) {
        return new GameDefinition.Challenge(prompt, List.of(first, second), correct, explanation);
    }
}

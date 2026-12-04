import java.io.IOException;
import java.util.ArrayList;
import java.nio.file.Files;
import java.nio.file.FileAlreadyExistsException;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.RejectedExecutionException;
import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import javafx.application.Platform;
import javafx.animation.AnimationTimer;
import javafx.animation.FadeTransition;
import javafx.animation.ParallelTransition;
import javafx.animation.TranslateTransition;
import javafx.application.Application;
import javafx.geometry.Insets;
import javafx.geometry.Pos;
import javafx.scene.AmbientLight;
import javafx.scene.Camera;
import javafx.scene.Group;
import javafx.scene.Node;
import javafx.scene.PerspectiveCamera;
import javafx.scene.PointLight;
import javafx.scene.Scene;
import javafx.scene.SubScene;
import javafx.scene.control.Button;
import javafx.scene.control.ComboBox;
import javafx.scene.control.Label;
import javafx.scene.control.PasswordField;
import javafx.scene.control.ProgressBar;
import javafx.scene.control.Slider;
import javafx.scene.control.TextArea;
import javafx.scene.control.TextField;
import javafx.scene.input.KeyCode;
import javafx.scene.input.KeyCombination;
import javafx.scene.input.KeyEvent;
import javafx.scene.input.MouseButton;
import javafx.scene.input.MouseEvent;
import javafx.scene.input.ScrollEvent;
import javafx.scene.layout.BorderPane;
import javafx.scene.layout.ColumnConstraints;
import javafx.scene.layout.GridPane;
import javafx.scene.layout.HBox;
import javafx.scene.layout.Pane;
import javafx.scene.layout.Priority;
import javafx.scene.layout.Region;
import javafx.scene.layout.StackPane;
import javafx.scene.layout.VBox;
import javafx.scene.paint.Color;
import javafx.scene.paint.PhongMaterial;
import javafx.scene.shape.Box;
import javafx.scene.shape.Line;
import javafx.stage.Stage;

public final class ITArcadeApp extends Application {
    private static final Color BG = Color.web("#050b1f");
    private static final Color CYAN = Color.web("#22d3ee");
    private static final Color TEXT = Color.web("#f5f8ff");
    private static final Color MUTED = Color.web("#8fa3cc");

    private final Set<KeyCode> pressedKeys = new HashSet<>();
    private final List<Node> gameDecorations = new ArrayList<>();
    private Path dataDirectory;
    private Stage stage;
    private StackPane root;
    private Group world;
    private SubScene background;
    private Arcade3DScene arcade;
    private AudioManager audio;
    private OnlineAccountClient accountClient;
    private OnlineAccountClient.Session activeSession;
    private PlayerProgress profile;
    private String installationId;
    private boolean accountFormVisible;
    private boolean closeSyncInProgress;
    private boolean closingAfterSync;
    private Label cloudStatus;
    private ScheduledFuture<?> pendingProgressSync;
    private final ExecutorService accountTasks = Executors.newSingleThreadExecutor(task -> {
        Thread thread = new Thread(task, "it-arcade-account");
        thread.setDaemon(true);
        return thread;
    });
    private final ScheduledExecutorService syncTasks = Executors.newSingleThreadScheduledExecutor(task -> {
        Thread thread = new Thread(task, "it-arcade-cloud-sync");
        thread.setDaemon(true);
        return thread;
    });
    private BugHunterSettings hunterSettings;
    private ArcadeGame activeGame;
    private ComboBox<String> difficultySelector;
    private Label timerLabel;
    private Label feedbackLabel;
    private Label scoreLabel;
    private Label runnerLabel;
    private Box runnerAvatar;
    private Box runnerWorldAvatar;
    private Pane typingTrack;
    private Label typingPrefix;
    private Label typingStats;
    private Label typingFeedback;
    private final Map<Integer, Label> typingWordNodes = new HashMap<>();
    private final List<HunterTarget> hunterTargets = new ArrayList<>();
    private final Random hunterRandom = new Random();
    private final Map<DigitalShieldGame.Tile, String> shieldPlacements = new HashMap<>();
    private AnimationTimer gameLoop;
    private long previousFrame;
    private int selectedDifficulty;
    private boolean inGameplay;
    private Pane hunterArena;
    private Label hunterHud;
    private VBox hunterObjectiveList;
    private ComboBox<Integer> hunterTerminalSelector;
    private Button hunterReactorButton;
    private double hunterSpawnClock;
    private double hunterFacing;
    private double hunterX;
    private double hunterZ;
    private double hunterMouseX;
    private double hunterMouseY;
    private boolean hunterRightMouseDragging;
    private double hunterPitch = -8.0;
    private Button hunterCameraToggle;
    private StackPane hunterViewport;
    private double hunterScore;
    private boolean hunterOnReactor;
    private Label phishingTimer;
    private VBox phishingFields;
    private VBox phishingActions;
    private Label phishingFeedback;
    private Label passwordPrompt;
    private VBox passwordChallenge;
    private Label passwordFeedback;
    private TextField passwordAnswer;
    private Label passwordStrength;
    private Label hardwareStatus;
    private VBox hardwareChallenge;
    private String selectedHardwarePart;
    private String selectedHardwareFunction;
    private ComboBox<String> hardwarePartSelector;
    private ComboBox<String> hardwareSlotSelector;
    private ComboBox<String> shieldTowerSelector;
    private Label shieldStatus;
    private Label shieldHud;
    private GridPane shieldGrid;
    private DigitalShieldGame.Phase shieldRenderedPhase;
    private Pane packetNetwork;
    private VBox packetActions;
    private Label packetHud;
    private Label packetTask;
    private Label packetFeedback;
    private String packetMovingTo;
    private int packetLastTaskIndex = -1;
    private TextArea debuggerEditor;
    private Label debuggerFeedback;
    private int debuggerSolved;
    private boolean specializedResultShown;
    private BugHunter3DScene hunterScene;

    private static final class HunterTarget {
        private final String type;
        private final Button node;
        private double x;
        private double z;
        private double age;

        private HunterTarget(String type, double x, double z, Button node) {
            this.type = type;
            this.x = x;
            this.z = z;
            this.node = node;
        }
    }

    private synchronized void cancelScheduledProgressSync() {
        if (pendingProgressSync != null) {
            pendingProgressSync.cancel(false);
            pendingProgressSync = null;
        }
    }

    @Override
    public void start(Stage primaryStage) {
        stage = primaryStage;
        try {
            dataDirectory = resolveDataDirectory();
            installationId = resolveInstallationId();
            accountClient = new OnlineAccountClient();
            hunterSettings = BugHunterSettings.load(dataDirectory.resolve("bug-hunter-settings.properties"));
            audio = AudioManager.fromSettings(AudioManager.defaultAssetsDirectory(),
                dataDirectory.resolve("settings.json"));
            world = Arcade3DScene.buildArcadeWorld();
            arcade = new Arcade3DScene(world, 1280, 720, BG);
            background = arcade.subScene();
            root = new StackPane(background);
            cloudStatus = text("", 12, TEXT);
            cloudStatus.setVisible(false);
            cloudStatus.setManaged(false);
            cloudStatus.setWrapText(true);
            cloudStatus.setMaxWidth(460);
            cloudStatus.setPadding(new Insets(8, 12, 8, 12));
            cloudStatus.setMouseTransparent(true);
            StackPane.setAlignment(cloudStatus, Pos.TOP_RIGHT);
            background.widthProperty().bind(root.widthProperty());
            background.heightProperty().bind(root.heightProperty());
            root.setStyle("-fx-background-color: #050b1f;");
            Scene scene = new Scene(root, 1280, 720, true);
            scene.addEventFilter(KeyEvent.KEY_PRESSED, event -> {
                if (inGameplay && activeGame instanceof BugHunterGame
                    && isHunterControlKey(event.getCode())) {
                    if (pressedKeys.add(event.getCode()) && hunterScene != null) {
                        if (event.getCode() == KeyCode.SPACE) {
                            hunterScene.jump();
                        } else if (event.getCode() == KeyCode.V) {
                            toggleHunterCamera();
                        }
                    }
                    event.consume();
                }
            });
            scene.addEventFilter(KeyEvent.KEY_RELEASED, event -> {
                if (activeGame instanceof BugHunterGame && isHunterControlKey(event.getCode())) {
                    pressedKeys.remove(event.getCode());
                    event.consume();
                }
            });
            scene.addEventFilter(MouseEvent.MOUSE_PRESSED, this::handleHunterMousePressed);
            scene.addEventFilter(MouseEvent.MOUSE_DRAGGED, this::updateHunterMouseLookIfActive);
            scene.addEventFilter(MouseEvent.MOUSE_RELEASED, event -> {
                if (event.getButton() == MouseButton.SECONDARY) {
                    hunterRightMouseDragging = false;
                }
            });
            scene.addEventFilter(ScrollEvent.SCROLL, this::handleHunterMouseScroll);
            scene.setOnKeyPressed(event -> onKeyPressed(event.getCode()));
            scene.setOnKeyReleased(event -> pressedKeys.remove(event.getCode()));
            stage.setTitle("IT ARCADE — PLAY. LEARN. LEVEL UP IN IT!");
            stage.setMinWidth(980);
            stage.setMinHeight(640);
            stage.setFullScreenExitKeyCombination(KeyCombination.NO_MATCH);
            stage.setScene(scene);
            stage.setOnCloseRequest(event -> {
                if (activeSession != null && !closingAfterSync) {
                    event.consume();
                    if (closeSyncInProgress) {
                        return;
                    }
                    closeSyncInProgress = true;
                    accountFormVisible = false;
                    setCloudStatus("SYNCING FINAL PROGRESS...", true);
                    OnlineAccountClient.Session session = activeSession;
                    Path progressFile = profileDirectory(session).resolve("arcade-progress.properties");
                    cancelScheduledProgressSync();
                    try {
                        syncTasks.execute(() -> {
                            try {
                                if (Files.isRegularFile(progressFile)) {
                                    accountClient.uploadProgress(session, Files.readAllBytes(progressFile));
                                }
                                accountClient.logout(session);
                                Platform.runLater(() -> {
                                    closingAfterSync = true;
                                    stage.close();
                                });
                            } catch (IOException | InterruptedException error) {
                                if (error instanceof InterruptedException) {
                                    Thread.currentThread().interrupt();
                                }
                                Platform.runLater(() -> {
                                    closeSyncInProgress = false;
                                    showMessage("FINAL CLOUD SAVE FAILED",
                                        "Your progress remains on this device, but could not be synced before closing: "
                                            + error.getMessage(),
                                        () -> {
                                            closingAfterSync = true;
                                            stage.close();
                                        });
                                });
                            }
                        });
                    } catch (RejectedExecutionException error) {
                        closeSyncInProgress = false;
                        showMessage("FINAL CLOUD SAVE FAILED",
                            "Your progress remains on this device, but could not be synced before closing: "
                                + error.getMessage(),
                            () -> {
                                closingAfterSync = true;
                                stage.close();
                            });
                    }
                    return;
                }
                stopGameLoop();
                audio.close();
                accountTasks.shutdownNow();
                syncTasks.shutdown();
            });
            stage.show();
            stage.setFullScreen(true);
            showAccountForm(false, "Sign in or create an online account to start your arcade profile.");
        } catch (Exception error) {
            showStartupError(error);
        }
    }

    private Path resolveDataDirectory() throws IOException {
        String configured = System.getenv("IT_ARCADE_DATA");
        Path preferred = configured == null || configured.isBlank()
            ? Paths.get("data").toAbsolutePath().normalize()
            : Paths.get(configured).toAbsolutePath().normalize();
        try {
            Files.createDirectories(preferred);
            return preferred;
        } catch (IOException error) {
            Path fallback = Paths.get(System.getProperty("user.home"), ".it_arcade");
            Files.createDirectories(fallback);
            return fallback;
        }
    }

    private void loadActiveProfile() throws IOException {
        if (activeSession == null) {
            throw new IllegalStateException("Sign in to an online account before loading progress.");
        }
        Path profileDirectory = profileDirectory(activeSession);
        profile = new PlayerProgress(profileDirectory, activeSession.username(),
            installationId, this::scheduleProgressSync);
        selectedDifficulty = profile.difficulty();
    }

    private String resolveInstallationId() throws IOException {
        Path file = dataDirectory.resolve("installation.id");
        if (Files.isRegularFile(file)) {
            return readInstallationId(file);
        }
        String generated = UUID.randomUUID().toString();
        try {
            Files.writeString(file, generated, StandardOpenOption.CREATE_NEW);
            return generated;
        } catch (FileAlreadyExistsException error) {
            return readInstallationId(file);
        }
    }

    private String readInstallationId(Path file) throws IOException {
        String value = Files.readString(file).strip();
        try {
            String canonical = UUID.fromString(value).toString();
            if (!canonical.equals(value)) {
                throw new IllegalArgumentException();
            }
            return canonical;
        } catch (IllegalArgumentException error) {
            throw new IOException("The local installation ID is invalid: " + file, error);
        }
    }

    private Path profileDirectory(OnlineAccountClient.Session session) {
        return dataDirectory.resolve("accounts").resolve(session.accountId());
    }

    private synchronized void scheduleProgressSync(Path progressFile) {
        OnlineAccountClient.Session session = activeSession;
        if (session == null || accountClient == null || syncTasks.isShutdown()) {
            return;
        }
        if (pendingProgressSync != null) {
            pendingProgressSync.cancel(false);
        }
        try {
            pendingProgressSync = syncTasks.schedule(() -> {
                try {
                    accountClient.uploadProgress(session, Files.readAllBytes(progressFile));
                    Platform.runLater(() -> {
                        if (activeSession != null
                                && activeSession.accountId().equals(session.accountId())) {
                            setCloudStatus("CLOUD SAVE SYNCED", true);
                        }
                    });
                } catch (IOException | InterruptedException error) {
                    if (error instanceof InterruptedException) {
                        Thread.currentThread().interrupt();
                    }
                    Platform.runLater(() -> {
                        if (activeSession != null
                                && activeSession.accountId().equals(session.accountId())) {
                            setCloudStatus("CLOUD SAVE FAILED: " + error.getMessage(), false);
                        }
                    });
                }
            }, 400, TimeUnit.MILLISECONDS);
        } catch (RejectedExecutionException error) {
            System.err.println("[account] Cloud sync was not scheduled: " + error.getMessage());
        }
    }

    private void setCloudStatus(String message, boolean success) {
        if (cloudStatus == null) {
            return;
        }
        cloudStatus.setText(message);
        cloudStatus.setStyle("-fx-background-color: " + (success ? "#123c37" : "#4b1825")
            + "; -fx-border-color: " + (success ? "#34d399" : "#ff4d5e")
            + "; -fx-border-radius: 6; -fx-background-radius: 6;");
        cloudStatus.setVisible(true);
        cloudStatus.setManaged(true);
        if (root != null && !root.getChildren().contains(cloudStatus)
                && activeSession != null && !accountFormVisible) {
            root.getChildren().add(cloudStatus);
        }
    }

    private Box neonBox(double width, double height, double depth, double x, double y,
                        double z, String color, double opacity) {
        Box box = new Box(width, height, depth);
        PhongMaterial material = new PhongMaterial(Color.web(color, opacity));
        material.setSpecularColor(Color.web("#ffffff", opacity * 0.65));
        box.setMaterial(material);
        box.setTranslateX(x);
        box.setTranslateY(y);
        box.setTranslateZ(z);
        return box;
    }

    private void setScreen(Node screen) {
        stopGameLoop();
        hunterScene = null;
        hunterViewport = null;
        if (!root.getChildren().contains(background)) {
            background.widthProperty().bind(root.widthProperty());
            background.heightProperty().bind(root.heightProperty());
        }
        root.getChildren().setAll(background, screen);
        if (cloudStatus != null && cloudStatus.isVisible()
                && activeSession != null && !accountFormVisible) {
            root.getChildren().add(cloudStatus);
        }
    }

    private void showMainMenu() {
        accountFormVisible = false;
        stopGameLoop();
        audio.playMusic(AudioManager.MENU);
        activeGame = null;
        inGameplay = false;
        timerLabel = null;
        resetWorld();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(22, 38, 20, 38));

        VBox header = new VBox(4);
        Label title = text("IT ARCADE", 38, CYAN);
        title.setStyle(title.getStyle() + "-fx-font-weight: bold; -fx-effect: dropshadow(gaussian, #22d3ee88, 16, 0.3, 0, 0);");
        header.getChildren().addAll(title,
            text("PLAY. LEARN. LEVEL UP IN IT!", 15, Color.web("#a855f7")),
            text("THE ULTIMATE 3D INFORMATION TECHNOLOGY ARCADE", 11, MUTED));
        Button accountButton = neonButton("ACCOUNT  /  " + profile.name().toUpperCase(), "#a855f7",
            this::showAccountManagement);
        HBox heading = new HBox(18, header, spacer(), accountButton);
        heading.setAlignment(Pos.CENTER_LEFT);
        page.setTop(heading);

        HBox profilePanel = new HBox(24);
        profilePanel.setAlignment(Pos.CENTER_LEFT);
        profilePanel.setPadding(new Insets(12, 16, 12, 16));
        profilePanel.setStyle(panelStyle("#a855f7"));
        profilePanel.getChildren().addAll(
            text("PLAYER  " + profile.name().toUpperCase(), 16, TEXT),
            text("TOTAL SCORE  " + profile.score(), 15, Color.web("#fbbf24")),
            text("COMPLETED  " + profile.completedGameCount() + "/9", 13, MUTED),
            text("LEVEL STARTS  " + profile.totalAttempts(), 13, MUTED),
            text("DIFFICULTY", 12, MUTED));
        difficultySelector = new ComboBox<>();
        difficultySelector.getItems().addAll("Beginner", "Intermediate", "Expert");
        difficultySelector.getSelectionModel().select(selectedDifficulty);
        difficultySelector.setStyle(controlStyle());
        difficultySelector.setOnAction(event -> {
            selectedDifficulty = difficultySelector.getSelectionModel().getSelectedIndex();
            try {
                profile.setDifficulty(selectedDifficulty);
            } catch (IOException error) {
                showMessage("SAVE ERROR", error.getMessage(), this::showMainMenu);
            }
        });
        profilePanel.getChildren().add(difficultySelector);
        page.setCenter(profilePanel);

        GridPane cards = new GridPane();
        cards.setHgap(16);
        cards.setVgap(12);
        cards.setPadding(new Insets(12, 0, 8, 0));
        for (int col = 0; col < 3; col++) {
            ColumnConstraints constraint = new ColumnConstraints();
            constraint.setPercentWidth(33.333);
            constraint.setHgrow(Priority.ALWAYS);
            cards.getColumnConstraints().add(constraint);
        }
        List<GameDefinition> definitions = GameCatalog.all();
        for (int i = 0; i < definitions.size(); i++) {
            GameDefinition definition = definitions.get(i);
            VBox card = createGameCard(definition);
            cards.add(card, i % 3, i / 3);
            GridPane.setHgrow(card, Priority.ALWAYS);
        }
        page.setBottom(cards);
        BorderPane.setMargin(profilePanel, new Insets(15, 0, 0, 0));
        setScreen(page);
    }

    private VBox createGameCard(GameDefinition definition) {
        VBox card = new VBox(6);
        card.setPadding(new Insets(10, 14, 10, 14));
        card.setMinHeight(128);
        card.setStyle(panelStyle(definition.accent()));
        Label number = text(String.format("%02d  /  IT ARCADE ORIGINAL", definition.number()),
            10, Color.web(definition.accent()));
        Label name = text(definition.title(), 16, TEXT);
        Label category = text(definition.category().toUpperCase(), 9, CYAN);
        Label status = text("LEVEL " + profile.unlockedLevel(definition.id()) + " UNLOCKED  ·  BEST "
            + gameBest(definition.id()), 10, MUTED);
        Button play = neonButton("OPEN GAME", definition.accent(), () -> showGameOverview(definition));
        HBox row = new HBox(10, status, spacer(), play);
        row.setAlignment(Pos.CENTER_LEFT);
        card.getChildren().addAll(number, name, category, row);
        return card;
    }

    private int gameBest(String gameId) {
        int best = 0;
        for (int level = 1; level <= 5; level++) {
            best += profile.bestScore(gameId, level);
        }
        return best;
    }

    private void showGameOverview(GameDefinition definition) {
        stopGameLoop();
        inGameplay = false;
        activeGame = null;
        resetWorld(definition.accent());
        VBox page = pageColumn();
        page.getChildren().addAll(
            text(String.format("GAME %02d   /   %s", definition.number(), definition.title()), 28,
                Color.web(definition.accent())),
            text(definition.subtitle(), 13, MUTED),
            panelText("MISSION", definition.story(), 14),
            panelText("OBJECTIVE", definition.objective(), 14),
            panelText("CONTROLS & RULES", definition.controls() + "\n" + definition.rules(), 12));
        GridPane levelGrid = new GridPane();
        levelGrid.setHgap(10);
        levelGrid.setVgap(10);
        for (int i = 0; i < definition.levels().size(); i++) {
            int level = i + 1;
            GameDefinition.LevelInfo info = definition.levels().get(i);
            Button levelButton = neonButton(
                String.format("LEVEL %d\n%s%s", level, info.name(),
                    level <= profile.unlockedLevel(definition.id()) ? "" : "\nLOCKED"),
                definition.accent(),
                () -> {
                    if (level <= profile.unlockedLevel(definition.id())) {
                        startLevel(definition, level);
                    }
                });
            levelButton.setPrefWidth(218);
            levelButton.setPrefHeight(62);
            levelGrid.add(levelButton, i % 3, i / 3);
        }
        HBox actions = new HBox(12,
            neonButton("BACK TO ARCADE", "#a855f7", this::showMainMenu));
        actions.setAlignment(Pos.CENTER);
        page.getChildren().addAll(levelGrid, actions);
        showScrollable(page);
    }

    private void startLevel(GameDefinition definition, int level) {
        try {
            profile.recordAttempt(definition.id());
        } catch (IOException error) {
            setCloudStatus("PROGRESS SAVE FAILED: " + error.getMessage(), false);
        }
        activeGame = GameFactory.create(definition.id());
        activeGame.startLevel(level, selectedDifficulty);
        hunterTargets.clear();
        hunterSpawnClock = 0;
        hunterScore = 0;
        hunterOnReactor = false;
        hunterFacing = 0;
        hunterX = 0;
        hunterZ = 0;
        shieldPlacements.clear();
        packetMovingTo = null;
        packetLastTaskIndex = -1;
        shieldRenderedPhase = null;
        selectedHardwarePart = null;
        selectedHardwareFunction = null;
        debuggerSolved = 0;
        specializedResultShown = false;
        showMissionBriefing();
    }

    private void showMissionBriefing() {
        inGameplay = false;
        GameDefinition definition = activeGame.definition();
        GameDefinition.LevelInfo level = activeGame.levelInfo();
        resetWorld(definition.accent());
        VBox page = pageColumn();
        page.getChildren().addAll(
            text(definition.title() + "  /  LEVEL " + activeGame.level(), 27,
                Color.web(definition.accent())),
            text(level.name(), 19, TEXT),
            panelText("MISSION BRIEFING", level.briefing(), 15),
            panelText("IT LESSON", level.lesson(), 14),
            text("TARGET TIME  " + level.targetSeconds() + " SECONDS  ·  "
                + new String[]{"BEGINNER", "INTERMEDIATE", "EXPERT"}[selectedDifficulty],
                12, Color.web("#fbbf24")),
            neonButton("START MISSION", definition.accent(), this::showGameplay),
            neonButton("BACK TO LEVELS", "#a855f7", () -> showGameOverview(definition)));
        page.setAlignment(Pos.CENTER);
        setScreen(page);
    }

    private void showGameplay() {
        if (activeGame == null) {
            showMainMenu();
            return;
        }
        inGameplay = true;
        audio.playMusic(activeGame.definition().id());
        resetWorld(activeGame.definition().accent(), activeGame instanceof CodeRunnerGame);
        if (activeGame instanceof CodeRunnerGame runner) {
            showRunner(runner);
        } else if (activeGame instanceof ItWordRainGame typing) {
            showTyping(typing, null);
        } else if (activeGame instanceof BugHunterGame hunter) {
            showBugHunter(hunter);
        } else if (activeGame instanceof PhishingDetectiveGame phishing) {
            showPhishingDetective(phishing);
        } else if (activeGame instanceof HardwareHeroGame hardware) {
            showHardwareHero(hardware);
        } else if (activeGame instanceof DigitalShieldGame shield) {
            showDigitalShield(shield);
        } else if (activeGame instanceof PacketDeliveryGame packet) {
            showPacketDelivery(packet);
        } else if (activeGame instanceof PasswordMasterGame password) {
            showPasswordMaster(password);
        } else if (activeGame instanceof JavaDebuggerGame debugger) {
            showJavaDebugger(debugger);
        } else {
            showQuiz((QuizArcadeGame) activeGame, null);
        }
        startGameLoop();
    }

    private void showQuiz(QuizArcadeGame game, String feedback) {
        GameDefinition definition = game.definition();
        GameDefinition.Challenge challenge = game.currentChallenge();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(24, 54, 24, 54));
        page.setTop(gameHeader(definition, game.level()));

        VBox center = new VBox(16);
        center.setAlignment(Pos.CENTER);
        center.setPadding(new Insets(22, 30, 22, 30));
        center.setMaxWidth(780);
        center.setStyle(panelStyle(definition.accent()));
        Label step = text("CHALLENGE " + (game.questionIndex() + 1) + " / " + game.questionCount()
            + "     SCORE " + game.levelScore() + "     LIVES " + game.lives(), 12, MUTED);
        Label prompt = text(challenge.prompt(), 20, TEXT);
        prompt.setWrapText(true);
        prompt.setMaxWidth(700);
        center.getChildren().addAll(step, prompt);
        for (int index = 0; index < challenge.choices().size(); index++) {
            int choice = index;
            Button option = neonButton((char) ('A' + index) + "   " + challenge.choices().get(index),
                definition.accent(), () -> answerQuiz(game, choice));
            option.setMaxWidth(Double.MAX_VALUE);
            option.setAlignment(Pos.CENTER_LEFT);
            center.getChildren().add(option);
        }
        if (feedback != null) {
            feedbackLabel = text(feedback, 12, Color.web("#34d399"));
            feedbackLabel.setWrapText(true);
            center.getChildren().add(feedbackLabel);
        }
        scoreLabel = text("EDUCATIONAL ARCADE  ·  " + definition.category().toUpperCase(),
            10, Color.web(definition.accent()));
        center.getChildren().add(scoreLabel);
        BorderPane.setAlignment(center, Pos.CENTER);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
    }

    private void answerQuiz(QuizArcadeGame game, int choice) {
        ArcadeGame.AnswerResult result = game.submit(Integer.toString(choice));
        audio.play(result.correct() ? AudioManager.Sfx.CORRECT : AudioManager.Sfx.WRONG);
        if (result.levelComplete()) {
            showResults();
            return;
        }
        showQuiz(game, (result.correct() ? "CORRECT  ·  " : "REVIEW  ·  ")
            + result.explanation());
        startGameLoop();
    }

    private void selectHunterTarget(HunterTarget target) {
        hunterHud.setText("Targeting " + target.type + " bug. Aim with the mouse and left-click to fire.");
        if (hunterScene != null) {
            hunterScene.setTargetKey(target);
        }
    }

    private void showBugHunter(BugHunterGame game) {
        stopGameLoop();
        GameDefinition definition = game.definition();
        double w = root.getWidth() > 0 ? root.getWidth() : 1280;
        double h = root.getHeight() > 0 ? root.getHeight() : 720;
        hunterScene = new BugHunter3DScene(w, h);
        hunterScene.applySettings(hunterSettings);
        hunterScene.clearBugs();
        hunterViewport = new StackPane(hunterScene.subScene());
        hunterRightMouseDragging = false;
        hunterPitch = -8.0;
        hunterScene.setCameraPitch(hunterPitch);
        hunterViewport.setStyle("-fx-background-color: transparent;");
        hunterViewport.setMaxSize(Double.MAX_VALUE, Double.MAX_VALUE);
        hunterScene.subScene().widthProperty().bind(hunterViewport.widthProperty());
        hunterScene.subScene().heightProperty().bind(hunterViewport.heightProperty());
        hunterScene.setOnFireRequested(() -> fireHunterNet(game));
        for (HunterTarget target : hunterTargets) {
            hunterScene.addBug(target, target.type, target.x, target.z,
                () -> aimAtHunterTarget(target));
        }

        BorderPane hudOverlay = new BorderPane();
        hudOverlay.setPickOnBounds(false);
        hudOverlay.setStyle("-fx-background-color: transparent;");
        hudOverlay.setPadding(new Insets(14, 28, 14, 28));
        VBox hudTop = new VBox(4);
        hudTop.setAlignment(Pos.CENTER);
        hudTop.setPadding(new Insets(8, 18, 8, 18));
        hudTop.setStyle("-fx-background-color: rgba(5,11,31,0.85); -fx-border-color: " + definition.accent()
            + "; -fx-border-radius: 6; -fx-background-radius: 6;");
        hudTop.setMaxWidth(680);
        hudTop.setMouseTransparent(true);
        hunterHud = text("", 13, TEXT);
        hunterObjectiveList = new VBox(2);
        hunterObjectiveList.setAlignment(Pos.CENTER);
        hudTop.getChildren().addAll(
            text("BUG HUNTER 3D  ·  THE DIGITAL INFECTION", 12, CYAN),
            hunterHud, hunterObjectiveList);

        HBox controls = new HBox(10);
        controls.setAlignment(Pos.CENTER);
        controls.setPadding(new Insets(8, 16, 8, 16));
        controls.setStyle("-fx-background-color: rgba(15,31,69,0.92); -fx-border-color: "
            + definition.accent() + "; -fx-border-radius: 6; -fx-background-radius: 6;");
        controls.setMaxWidth(900);

        hunterTerminalSelector = new ComboBox<>();
        for (int i = 0; i < game.mission().spec().terminals(); i++) {
            hunterTerminalSelector.getItems().add(i);
        }
        if (!hunterTerminalSelector.getItems().isEmpty()) {
            hunterTerminalSelector.getSelectionModel().selectFirst();
        } else {
            hunterTerminalSelector.setDisable(true);
        }
        hunterTerminalSelector.setPromptText("Terminal");
        hunterTerminalSelector.setStyle(controlStyle());

        Button swing = neonButton("SWING NET", definition.accent(), () -> {
            fireHunterNet(game);
        });
        Button collect = neonButton("COLLECT FRAGMENT", "#fbbf24", () -> {
            if (game.mission().fragmentsCollected() < game.mission().fragmentsDropped()) {
                List<String> events = game.mission().collectFragment();
                if (hunterScene != null) {
                    hunterScene.burst(0, 0, Color.web("#fbbf24"), 16);
                }
                if (events.contains("null_hint")) {
                    hunterHud.setText("Fragment recovered. CHECK THE UNDEFINED REACTOR.");
                } else if (events.contains("null_reveal")) {
                    hunterHud.setText("Final fragment recovered. THE REACTOR IS READY.");
                } else {
                    hunterHud.setText("Data fragment collected.");
                }
                updateBugHunterDisplay(game);
            }
        });
        hunterReactorButton = neonButton("HOLD REACTOR PAD", "#34d399", () -> {
            hunterOnReactor = !hunterOnReactor;
            hunterReactorButton.setText(hunterOnReactor ? "LEAVE REACTOR PAD" : "HOLD REACTOR PAD");
        });
        hunterCameraToggle = neonButton(cameraModeLabel(hunterScene.cameraMode()),
            "#22d3ee", this::toggleHunterCamera);
        controls.getChildren().addAll(text("TERMINAL", 11, MUTED), hunterTerminalSelector,
            swing, collect, hunterReactorButton, hunterCameraToggle);
        hunterReactorButton.setDisable(!game.mission().spec().reactor());

        Label helpHint = text("W / S move · A / D strafe · Right-click + drag to look · Left-click swing · V camera · SPACE jump", 11, MUTED);
        helpHint.setStyle("-fx-background-color: rgba(5,11,31,0.70); -fx-padding: 3 8 3 8; -fx-background-radius: 4; -fx-font-family: 'Consolas'; -fx-font-size: 11px;");

        VBox topOverlay = new VBox(8, gameHeader(definition, game.level()), hudTop);
        topOverlay.setAlignment(Pos.TOP_CENTER);
        topOverlay.setPickOnBounds(false);
        hudOverlay.setTop(topOverlay);

        VBox bottomOverlay = new VBox(8, controls, helpHint, gameFooter());
        bottomOverlay.setAlignment(Pos.BOTTOM_CENTER);
        bottomOverlay.setPickOnBounds(false);
        hudOverlay.setBottom(bottomOverlay);

        root.getChildren().setAll(hunterViewport, hudOverlay);
        updateBugHunterDisplay(game);
    }

    private void updateBugHunter(BugHunterGame game, double dt) {
        BugHunterGame.Mission mission = game.mission();
        game.advanceNet(dt);
        hunterSpawnClock += dt;
        if (!mission.objectivesDone() && hunterSpawnClock >= mission.spawnInterval()) {
            hunterSpawnClock = 0;
            Map<String, Integer> alive = new HashMap<>();
            for (HunterTarget target : hunterTargets) {
                alive.merge(target.type, 1, Integer::sum);
            }
            String type = mission.chooseSpawn(alive, hunterRandom);
            if (type != null) {
                double angle = hunterRandom.nextDouble() * Math.PI * 2;
                double radius = 1.1 + hunterRandom.nextDouble() * 3.8;
                double x = Math.cos(angle) * radius;
                double z = Math.sin(angle) * radius;
                Button node = neonButton(type.toUpperCase(), hunterColor(type), () -> {});
                node.setPrefWidth(84);
                node.setPrefHeight(32);
                HunterTarget target = new HunterTarget(type, x, z, node);
                node.setOnAction(event -> selectHunterTarget(target));
                hunterTargets.add(target);
                if (hunterScene != null) {
                    hunterScene.addBug(target, type, x, z,
                        () -> aimAtHunterTarget(target));
                }
                if (hunterArena != null) {
                    hunterArena.getChildren().add(node);
                }
            }
        }

        List<HunterTarget> escaped = new ArrayList<>();
        List<HunterTarget> captured = new ArrayList<>();
        for (HunterTarget target : hunterTargets) {
            target.age += dt;
            double direction = Math.atan2(-target.x, -target.z);
            target.x += Math.sin(direction) * dt * 0.18;
            target.z += Math.cos(direction) * dt * 0.18;
            if (hunterArena != null) {
                target.node.setLayoutX(310 + target.x * 36 - 42);
                target.node.setLayoutY(145 + target.z * 36 - 16);
            }
            if (hunterScene != null) {
                hunterScene.updateBugPosition(target, target.x, target.z);
            }
            double targetHeight = hunterScene == null ? 1.0 : hunterScene.bugHeight(target);
            double hunterEyeHeight = hunterScene == null
                ? BugHunter3DScene.FPP_CAMERA_HEIGHT : hunterScene.fppCameraHeight();
            if (game.netHits(hunterX, hunterZ, hunterFacing, hunterPitch,
                    hunterEyeHeight / BugHunter3DScene.ARENA_SCALE,
                    target.x, target.z, 0.38, targetHeight)) {
                Integer terminal = hunterTerminalSelector == null
                    || hunterTerminalSelector.getSelectionModel().isEmpty()
                    ? null : hunterTerminalSelector.getValue();
                BugHunterGame.CaptureResult result = mission.capture(target.type, terminal);
                hunterScore += result.pointsAwarded();
                captured.add(target);
                hunterHud.setText("Captured " + target.type + " bug  ·  +" + result.pointsAwarded()
                    + (result.events().contains("terminal_restored") ? "  ·  TERMINAL RESTORED" : "")
                    + (result.events().contains("fragment_drop") ? "  ·  FRAGMENT DROPPED" : ""));
            } else if (target.age > 35 || Math.hypot(target.x, target.z) > 8) {
                escaped.add(target);
                mission.escape();
                hunterHud.setText("A bug escaped. " + mission.lives() + " hunter lives remain.");
            }
        }
        for (HunterTarget target : captured) {
            hunterTargets.remove(target);
            if (hunterArena != null) {
                hunterArena.getChildren().remove(target.node);
            }
            if (hunterScene != null) {
                hunterScene.removeBug(target, true);
            }
        }
        for (HunterTarget target : escaped) {
            hunterTargets.remove(target);
            if (hunterArena != null) {
                hunterArena.getChildren().remove(target.node);
            }
            if (hunterScene != null) {
                hunterScene.removeBug(target, false);
            }
        }
        if (hunterScene != null) {
            hunterScene.update(dt, hunterFacing, game.net());
        }
        if (mission.objectivesDone()) {
            hunterReactorButton.setDisable(!mission.reactorPhase());
        }
        if (mission.complete()) {
            showSpecializedResults(true, (int) hunterScore,
                "BUGS  " + mission.captured().values().stream().mapToInt(Integer::intValue).sum()
                    + "   ·  FRAGMENTS  " + mission.fragmentsCollected()
                    + "   ·  LIVES  " + mission.lives(),
                game.levelInfo().lesson());
            return;
        }
        if (mission.lives() <= 0) {
            showSpecializedResults(false, (int) hunterScore,
                "BUGS CAPTURED  " + mission.captured().values().stream().mapToInt(Integer::intValue).sum()
                    + "   ·  ESCAPED  " + mission.escaped(),
                game.levelInfo().lesson());
            return;
        }
        if (mission.reactorPhase()) {
            if (hunterScene != null) {
                hunterScene.setReactorState(hunterOnReactor, mission.reactorTime());
            }
            if (mission.updateReactor(hunterOnReactor, dt)) {
                showSpecializedResults(true, (int) hunterScore + 100,
                    "REACTOR STABILIZED  ·  FRAGMENTS  " + mission.fragmentsCollected(),
                    game.levelInfo().lesson());
                return;
            }
        }
        updateBugHunterDisplay(game);
    }

    private void updateBugHunterDisplay(BugHunterGame game) {
        if (hunterHud == null || hunterObjectiveList == null) {
            return;
        }
        BugHunterGame.Mission mission = game.mission();
        hunterObjectiveList.getChildren().setAll(mission.objectiveLines().stream()
            .map(line -> text("•  " + line, 11, mission.objectivesDone() ? Color.web("#34d399") : MUTED))
            .toList());
        String net = game.net().phase() == BugHunterGame.NetState.Phase.IDLE
            ? String.format("READY IN %.1fs", game.net().cooldown())
            : game.net().phase().name();
        hunterHud.setText(String.format("SCORE  %d   ·   LIVES  %d   ·   BUGS IN ARENA  %d   ·   NET  %s",
            (int) hunterScore, mission.lives(), hunterTargets.size(), net));
    }

    private String hunterColor(String type) {
        return switch (type) {
            case "elite", "armored" -> "#ff4d5e";
            case "hopper", "speed" -> "#fbbf24";
            default -> "#22d3ee";
        };
    }

    private void showPhishingDetective(PhishingDetectiveGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(20, 42, 20, 42));
        page.setTop(gameHeader(definition, game.level()));
        phishingTimer = timerLabel;
        VBox center = new VBox(10);
        center.setAlignment(Pos.CENTER);
        center.setMaxWidth(850);
        center.setPadding(new Insets(18));
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("PHISHING DETECTIVE  ·  INSPECT A FICTIONAL EMAIL BEFORE CLASSIFYING IT",
                13, CYAN),
            text("All addresses and links are reserved example/test domains. Never enter real credentials.",
                10, MUTED));
        phishingFields = new VBox(6);
        phishingActions = new VBox(8);
        phishingFeedback = text("", 12, TEXT);
        center.getChildren().addAll(phishingFields, phishingFeedback, phishingActions);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        renderPhishingRound(game);
    }

    private void renderPhishingRound(PhishingDetectiveGame game) {
        if (phishingFields == null || game.finished()) {
            return;
        }
        PhishingDetectiveGame.EmailRound round = game.currentRound();
        PhishingDetectiveGame.Scenario email = game.currentEmail();
        phishingFields.getChildren().clear();
        phishingFields.getChildren().add(text("FROM  " + email.senderName()
            + (round.hideAddress() ? "" : "  <" + email.senderAddress() + ">"),
            13, Color.web("#fbbf24")));
        phishingFields.getChildren().add(text("SUBJECT  " + email.subject(), 14, TEXT));
        for (PhishingDetectiveGame.Field field : round.fields()) {
            if (field.key().equals("sender") || field.key().equals("subject")) {
                continue;
            }
            VBox row = new VBox(3);
            row.setPadding(new Insets(6));
            row.setStyle(panelStyle("#3b82f6"));
            if (!field.label().isBlank()) {
                row.getChildren().add(text(field.label(), 10, CYAN));
            }
            Label content = text(field.text(), 12, TEXT);
            row.getChildren().add(content);
            Button inspect = neonButton("INSPECT", "#22d3ee", () -> inspectPhishingField(game, field.key()));
            row.getChildren().add(inspect);
            phishingFields.getChildren().add(row);
        }
        HBox inspectActions = new HBox(8);
        inspectActions.setAlignment(Pos.CENTER);
        for (String key : List.of("sender", "subject")) {
            String label = key.equals("sender") ? "INSPECT SENDER" : "INSPECT SUBJECT";
            inspectActions.getChildren().add(neonButton(label, "#22d3ee",
                () -> inspectPhishingField(game, key)));
        }
        phishingFields.getChildren().add(inspectActions);
        phishingActions.getChildren().clear();
        if (round.done()) {
            phishingActions.getChildren().addAll(
                neonButton("NEXT EMAIL", "#3b82f6", () -> {
                    if (game.emailIndex() + 1 >= game.emailsInLevel()) {
                        finishPhishing(game);
                    } else {
                        game.nextEmail();
                        phishingFeedback.setText("");
                        renderPhishingRound(game);
                    }
                }),
                text("Email " + (game.emailIndex() + 1) + "/" + game.emailsInLevel()
                    + " classified. Review the explanation, then continue.", 11, MUTED));
        } else {
            HBox verdicts = new HBox(10,
                neonButton("PHISHING", "#ff4d5e", () -> classifyPhishing(game, true)),
                neonButton("LEGITIMATE", "#34d399", () -> classifyPhishing(game, false)),
                neonButton("HINT  (-" + PhishingDetectiveGame.HINT_PENALTY + ")", "#fbbf24", () -> {
                    phishingFeedback.setText(game.hint());
                    phishingFeedback.setTextFill(Color.web("#fbbf24"));
                }));
            verdicts.setAlignment(Pos.CENTER);
            phishingActions.getChildren().add(verdicts);
            phishingActions.getChildren().add(text("EMAIL  " + (game.emailIndex() + 1) + "/"
                + game.emailsInLevel() + "   ·   CLUES FOUND  " + round.found().size()
                + "   ·   SCORE  " + game.levelScore(), 11, MUTED));
        }
    }

    private void inspectPhishingField(PhishingDetectiveGame game, String field) {
        PhishingDetectiveGame.Inspection inspection = game.inspect(field);
        phishingFeedback.setText(inspection.text()
            + (inspection.points() > 0 ? "  (+" + inspection.points() + " points)" : ""));
        phishingFeedback.setTextFill(inspection.kind().equals("clue")
            ? Color.web("#fbbf24") : Color.web("#34d399"));
        renderPhishingRound(game);
    }

    private void classifyPhishing(PhishingDetectiveGame game, boolean phishing) {
        PhishingDetectiveGame.Verdict verdict = game.classify(phishing);
        audio.play(verdict.correct() ? AudioManager.Sfx.CORRECT : AudioManager.Sfx.WRONG);
        phishingFeedback.setText((verdict.correct() ? "CORRECT. " : "NOT QUITE. ")
            + verdict.explanation() + (verdict.missedClues().isEmpty() ? ""
                : "\nMissed clues: " + String.join(", ", verdict.missedClues())));
        phishingFeedback.setTextFill(verdict.correct()
            ? Color.web("#34d399") : Color.web("#ff4d5e"));
        renderPhishingRound(game);
        if (game.finished()) {
            finishPhishing(game);
        }
    }

    private void finishPhishing(PhishingDetectiveGame game) {
        showSpecializedResults(game.levelPassed(), game.levelScore(),
            "EMAILS  " + game.emailsInLevel() + "   ·   CORRECT  " + game.correctAnswers()
                + "/" + game.emailsInLevel() + "   ·   CLUES  " + game.campaignCluesFound()
                + "   ·   HINTS  " + game.levelHints(),
            game.levelInfo().lesson());
    }

    private void showHardwareHero(HardwareHeroGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(18, 38, 18, 38));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(10);
        center.setAlignment(Pos.CENTER);
        center.setMaxWidth(900);
        center.setPadding(new Insets(18));
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("HARDWARE HERO  ·  IDENTIFY, MATCH, OR ASSEMBLE COMPONENTS", 14, CYAN),
            text("Use the labels and component specifications to complete this level's hands-on task.",
                11, MUTED));
        hardwareChallenge = new VBox(10);
        hardwareChallenge.setAlignment(Pos.CENTER);
        hardwareStatus = text("", 12, TEXT);
        center.getChildren().addAll(hardwareChallenge, hardwareStatus);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        renderHardwareChallenge(game);
    }

    private void renderHardwareChallenge(HardwareHeroGame game) {
        if (hardwareChallenge == null) {
            return;
        }
        hardwareChallenge.getChildren().clear();
        if (game.level() == 1) {
            HardwareHeroGame.IdentificationSession session = game.identification();
            if (session.complete()) {
                finishHardware(game);
                return;
            }
            hardwareChallenge.getChildren().add(text(session.current().prompt(), 18, TEXT));
            GridPane components = new GridPane();
            components.setHgap(8);
            components.setVgap(8);
            int index = 0;
            for (Map.Entry<String, HardwareHeroGame.Component> entry
                    : HardwareHeroGame.components().entrySet()) {
                String id = entry.getKey();
                Button choice = neonButton(entry.getValue().name(), game.definition().accent(), () -> {
                    HardwareHeroGame.IdentificationResult result = game.identify(id);
                    hardwareStatus.setText(result.message());
                    hardwareStatus.setTextFill(result.correct()
                        ? Color.web("#34d399") : Color.web("#ff4d5e"));
                    renderHardwareChallenge(game);
                });
                choice.setPrefWidth(245);
                components.add(choice, index % 2, index / 2);
                index++;
            }
            hardwareChallenge.getChildren().addAll(components,
                neonButton("HINT  (-10)", "#fbbf24", () -> {
                    hardwareStatus.setText(game.hint());
                    hardwareStatus.setTextFill(Color.web("#fbbf24"));
                }));
        } else if (game.level() == 3 || game.level() == 4) {
            HardwareHeroGame.MatchSession session = game.matching();
            if (session.complete()) {
                finishHardware(game);
                return;
            }
            hardwareChallenge.getChildren().addAll(
                text("Select one component and the matching function.", 15, TEXT),
                text("SELECTED  " + (selectedHardwarePart == null ? "component —" : selectedHardwarePart)
                    + "   /   " + (selectedHardwareFunction == null ? "function —" : "function chosen"),
                    11, MUTED));
            GridPane pairs = new GridPane();
            pairs.setHgap(10);
            pairs.setVgap(8);
            for (int i = 0; i < session.pairs().size(); i++) {
                HardwareHeroGame.MatchPair pair = session.pairs().get(i);
                boolean matched = session.matchedComponents().contains(pair.componentId());
                Button component = neonButton(HardwareHeroGame.components()
                    .get(pair.componentId()).shortName(),
                    matched ? "#34d399" : game.definition().accent(), () -> {
                        selectedHardwarePart = pair.componentId();
                        attemptHardwareMatch(game);
                    });
                Button function = neonButton(pair.function(), matched ? "#34d399" : "#3b82f6", () -> {
                    selectedHardwareFunction = pair.function();
                    attemptHardwareMatch(game);
                });
                component.setDisable(matched);
                function.setDisable(matched);
                component.setPrefWidth(180);
                function.setPrefWidth(510);
                pairs.add(component, 0, i);
                pairs.add(function, 1, i);
            }
            hardwareChallenge.getChildren().addAll(pairs,
                neonButton("HINT  (-10)", "#fbbf24", () -> {
                    hardwareStatus.setText(game.hint());
                    hardwareStatus.setTextFill(Color.web("#fbbf24"));
                }));
        } else {
            HardwareHeroGame.Assembly assembly = game.assembly();
            if (assembly.complete()) {
                finishHardware(game);
                return;
            }
            hardwareChallenge.getChildren().addAll(
                text("PARTS TRAY", 12, CYAN),
                text("Choose a part and the motherboard slot where it belongs. Compatibility is checked.",
                    11, MUTED));
            hardwarePartSelector = new ComboBox<>();
            hardwarePartSelector.setPromptText("Select a part");
            hardwarePartSelector.setStyle(controlStyle());
            assembly.tray().entrySet().stream().sorted(Map.Entry.comparingByKey())
                .forEach(entry -> hardwarePartSelector.getItems().add(entry.getKey()
                    + "  ·  " + entry.getValue().label()));
            hardwareSlotSelector = new ComboBox<>();
            hardwareSlotSelector.setPromptText("Select a slot");
            hardwareSlotSelector.setStyle(controlStyle());
            for (String slot : HardwareHeroGame.parts().keySet().stream().sorted().toList()) {
                hardwareSlotSelector.getItems().add(slot);
            }
            Button install = neonButton("INSTALL PART", game.definition().accent(), () -> {
                if (hardwarePartSelector.getSelectionModel().isEmpty()
                    || hardwareSlotSelector.getSelectionModel().isEmpty()) {
                    hardwareStatus.setText("Choose both a part and a slot.");
                    return;
                }
                String partId = hardwarePartSelector.getValue().split("  ·  ", 2)[0];
                HardwareHeroGame.InstallResult result = game.install(partId, hardwareSlotSelector.getValue());
                hardwareStatus.setText(result.message());
                hardwareStatus.setTextFill(result.success()
                    ? Color.web("#34d399") : Color.web("#ff4d5e"));
                renderHardwareChallenge(game);
            });
            GridPane slots = new GridPane();
            slots.setHgap(8);
            slots.setVgap(6);
            for (int i = 0; i < assembly.requiredSlots().size(); i++) {
                String slot = assembly.requiredSlots().get(i);
                String installed = assembly.filledSlots().getOrDefault(slot, "empty");
                slots.add(text(slot.toUpperCase() + "  ·  " + installed, 11,
                    installed.equals("empty") ? MUTED : Color.web("#34d399")), i % 2, i / 2);
            }
            hardwareChallenge.getChildren().addAll(new HBox(8, hardwarePartSelector,
                    hardwareSlotSelector, install), slots,
                neonButton("HINT  (-10)", "#fbbf24", () -> {
                    hardwareStatus.setText(game.hint());
                    hardwareStatus.setTextFill(Color.web("#fbbf24"));
                }));
        }
        hardwareChallenge.getChildren().add(text("LEVEL SCORE  " + game.levelScore()
            + "   ·   HINTS  " + game.levelHints(), 11, MUTED));
    }

    private void attemptHardwareMatch(HardwareHeroGame game) {
        if (selectedHardwarePart == null || selectedHardwareFunction == null) {
            hardwareStatus.setText("Choose one component and one function.");
            return;
        }
        HardwareHeroGame.MatchResult result = game.match(selectedHardwarePart, selectedHardwareFunction);
        hardwareStatus.setText(result.message());
        hardwareStatus.setTextFill(result.correct()
            ? Color.web("#34d399") : Color.web("#ff4d5e"));
        selectedHardwarePart = null;
        selectedHardwareFunction = null;
        renderHardwareChallenge(game);
    }

    private void finishHardware(HardwareHeroGame game) {
        showSpecializedResults(true, game.levelScore(),
            "HARDWARE TASK COMPLETE  ·  HINTS  " + game.levelHints(),
            game.levelInfo().lesson());
    }

    private void showDigitalShield(DigitalShieldGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(14, 28, 14, 28));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(8);
        center.setAlignment(Pos.CENTER);
        center.setStyle(panelStyle(definition.accent()));
        center.setPadding(new Insets(12));
        center.getChildren().addAll(
            text("DIGITAL SHIELD  ·  PLACE DEFENSES, THEN SURVIVE EVERY THREAT WAVE", 13, CYAN),
            text("Build between waves. Click an empty tile to place the selected tower; data paths are blocked.",
                10, MUTED));
        shieldGrid = new GridPane();
        shieldGrid.setHgap(2);
        shieldGrid.setVgap(2);
        shieldGrid.setAlignment(Pos.CENTER);
        shieldTowerSelector = new ComboBox<>();
        shieldTowerSelector.setStyle(controlStyle());
        for (Map.Entry<String, DigitalShieldGame.TowerInfo> item
                : DigitalShieldGame.towerTypes().entrySet()) {
            shieldTowerSelector.getItems().add(item.getKey() + "  ·  " + item.getValue().name()
                + "  (" + (int) item.getValue().cost() + ")");
        }
        shieldTowerSelector.getSelectionModel().selectFirst();
        Button wave = neonButton("START WAVE", "#ff4d5e", () -> {
            if (game.startWave()) {
                shieldStatus.setText("Wave " + game.currentWave() + " active. Defenses are engaging threats.");
                updateShieldGrid(game);
            }
        });
        shieldHud = text("", 12, TEXT);
        shieldStatus = text("", 11, MUTED);
        HBox controls = new HBox(8, shieldTowerSelector, wave);
        controls.setAlignment(Pos.CENTER);
        VBox audit = new VBox(2);
        audit.setAlignment(Pos.CENTER);
        audit.getChildren().add(text("FIREWALL POLICY AUDIT", 10, CYAN));
        DigitalShieldGame.evaluateFirewallRecords().entrySet().stream()
            .sorted(Map.Entry.comparingByKey()).forEach(entry ->
                audit.getChildren().add(text(entry.getKey() + "  ·  "
                    + entry.getValue().decision() + "  ·  " + entry.getValue().explanation(),
                    9, MUTED)));
        center.getChildren().addAll(shieldHud, shieldGrid, controls, shieldStatus, audit);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        updateShieldGrid(game);
        shieldRenderedPhase = game.phase();
        updateShieldHud(game);
    }

    private void updateShieldGrid(DigitalShieldGame game) {
        if (shieldGrid == null) {
            return;
        }
        shieldGrid.getChildren().clear();
        for (int row = 0; row < 8; row++) {
            for (int column = 0; column < 12; column++) {
                int col = column;
                int r = row;
                DigitalShieldGame.Tile tile = new DigitalShieldGame.Tile(col, r);
                boolean placed = shieldPlacements.containsKey(tile);
                boolean open = game.canPlace(col, r);
                Button cell = new Button(placed
                    ? shieldPlacements.get(tile).substring(0, 2).toUpperCase()
                    : open ? "·" : "PATH");
                cell.setPrefSize(43, 26);
                String color = placed ? "#34d399" : open ? "#3b82f6" : "#a855f7";
                cell.setStyle("-fx-background-color: rgba(15,31,69,0.94); -fx-text-fill: #f5f8ff;"
                    + "-fx-border-color: " + color + "; -fx-font-family: 'Consolas';"
                    + "-fx-font-size: 8px; -fx-padding: 2;");
                cell.setDisable(!open || game.phase() != DigitalShieldGame.Phase.BUILD);
                cell.setOnAction(event -> {
                    String selected = shieldTowerSelector.getValue();
                    String kind = selected == null ? "firewall" : selected.split("  ·  ", 2)[0];
                    String result = game.placeTower(kind, col, r);
                    shieldStatus.setText(result);
                    shieldStatus.setTextFill(result.endsWith("online.")
                        ? Color.web("#34d399") : Color.web("#fbbf24"));
                    if (result.endsWith("online.")) {
                        shieldPlacements.put(tile, kind);
                    }
                    updateShieldGrid(game);
                    updateShieldHud(game);
                });
                shieldGrid.add(cell, col, row);
            }
        }
    }

    private void updateShieldHud(DigitalShieldGame game) {
        if (shieldHud != null) {
            shieldHud.setText(String.format("PHASE  %s   ·   WAVE  %d/%d   ·   ENERGY  %.0f"
                    + "   ·   INTEGRITY  %.0f/%.0f   ·   THREATS  %d   ·   BLOCKED  %d"
                    + "   ·   SCORE  %.0f",
                game.phase(), game.currentWave(), game.waveCount(), game.energy(),
                game.integrity(), game.maximumIntegrity(), game.activeThreatCount(),
                game.blockedCount(), game.score()));
        }
    }

    private void updateDigitalShield(DigitalShieldGame game, double dt) {
        game.tick(dt);
        updateShieldHud(game);
        if (shieldRenderedPhase != game.phase()) {
            shieldRenderedPhase = game.phase();
            updateShieldGrid(game);
        }
        if (game.phase() == DigitalShieldGame.Phase.COMPLETE) {
            showSpecializedResults(true, (int) game.score(),
                "WAVES  " + game.waveCount() + "   ·   BLOCKED  " + game.blockedCount()
                    + "   ·   PROTECTED SERVERS  " + game.protectedNodeCount()
                    + "/" + game.serverNodeCount(),
                game.levelInfo().lesson());
        } else if (game.phase() == DigitalShieldGame.Phase.FAILED) {
            showSpecializedResults(false, (int) game.score(),
                "DEFENSE BREACHED  ·  BLOCKED  " + game.blockedCount()
                    + "   ·   INTEGRITY  " + (int) game.integrity(),
                game.levelInfo().lesson());
        }
    }

    private void showPacketDelivery(PacketDeliveryGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(16, 34, 16, 34));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(8);
        center.setAlignment(Pos.CENTER);
        center.setPadding(new Insets(12));
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("PACKET DELIVERY  ·  IDENTIFY NETWORK DEVICES, LEARN SWITCHING, ROUTE PACKETS",
                13, CYAN),
            text("Select network nodes to answer or move the router along connected links.", 10, MUTED));
        packetTask = text("", 15, TEXT);
        packetNetwork = new Pane();
        packetNetwork.setPrefSize(700, 330);
        packetNetwork.setMinSize(700, 330);
        packetNetwork.setMaxSize(700, 330);
        packetNetwork.setStyle("-fx-background-color: rgba(3,10,33,0.96);"
            + "-fx-border-color: " + definition.accent() + "; -fx-border-radius: 6;"
            + " -fx-background-radius: 6;");
        drawPacketNetwork(game);
        packetHud = text("", 11, MUTED);
        packetFeedback = text("", 12, TEXT);
        packetActions = new VBox(6);
        packetActions.setAlignment(Pos.CENTER);
        center.getChildren().addAll(packetTask, packetNetwork, packetHud, packetFeedback, packetActions);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        renderPacketTask(game);
        updatePacketDisplay(game);
    }

    private void drawPacketNetwork(PacketDeliveryGame game) {
        packetNetwork.getChildren().clear();
        Map<String, PacketDeliveryGame.NetworkNode> nodes = game.networkNodes();
        for (PacketDeliveryGame.NetworkEdge edge : game.networkEdges()) {
            double[] a = packetPoint(game.node(edge.a()));
            double[] b = packetPoint(game.node(edge.b()));
            Line line = new Line(a[0], a[1], b[0], b[1]);
            line.setStroke(Color.web(edge.congested() ? "#fbbf24" : "#3b82f6", 0.8));
            line.setStrokeWidth(edge.congested() ? 3 : 2);
            packetNetwork.getChildren().add(line);
        }
        for (PacketDeliveryGame.NetworkNode node : nodes.values()) {
            double[] point = packetPoint(node);
            Button button = neonButton(node.id() + "\n" + node.kind().toUpperCase(),
                node.kind().equals("server") ? "#34d399" : "#22d3ee",
                () -> selectPacketNode(game, node.id()));
            button.setPrefSize(94, 48);
            button.setLayoutX(point[0] - 47);
            button.setLayoutY(point[1] - 24);
            packetNetwork.getChildren().add(button);
        }
    }

    private double[] packetPoint(PacketDeliveryGame.NetworkNode node) {
        return new double[] {350 + node.x() * 62, 165 + node.y() * 48};
    }

    private void renderPacketTask(PacketDeliveryGame game) {
        packetActions.getChildren().clear();
        String type = game.missionTaskType();
        if (type.equals("identify")) {
            packetTask.setText("IDENTIFY DEVICE  ·  Select the " + game.missionTarget().toUpperCase());
        } else if (type.equals("switch")) {
            packetTask.setText("SWITCH FRAME  ·  Find destination " + game.switchDestinationMac()
                + " in the forwarding table.");
            HBox choices = new HBox(6);
            choices.setAlignment(Pos.CENTER);
            game.switchTable().entrySet().stream().sorted(Map.Entry.comparingByKey())
                .forEach(entry -> choices.getChildren().add(neonButton(
                    "PORT " + entry.getKey() + "\n" + entry.getValue(), "#3b82f6",
                    () -> answerPacketSwitch(game, Integer.toString(entry.getKey())))));
            choices.getChildren().add(neonButton("FLOOD", "#a855f7",
                () -> answerPacketSwitch(game, "flood")));
            packetActions.getChildren().addAll(text("FORWARDING TABLE", 10, CYAN), choices);
        } else if (type.equals("deliver")) {
            packetTask.setText((game.carryingPacket() ? "DELIVER PACKET TO " : "PICK UP PACKET AT ")
                + (game.carryingPacket() ? game.missionDestination() : game.missionTarget()));
        } else {
            packetTask.setText("NETWORK MISSION COMPLETE");
        }
        packetLastTaskIndex = game.missionTaskIndex();
    }

    private void selectPacketNode(PacketDeliveryGame game, String nodeId) {
        String type = game.missionTaskType();
        if (type.equals("identify")) {
            PacketDeliveryGame.ActionResult result = game.identifyDevice(nodeId);
            packetFeedback.setText(result.explanation());
            packetFeedback.setTextFill(result.correct()
                ? Color.web("#34d399") : Color.web("#fbbf24"));
        } else if (type.equals("deliver")) {
            String result = game.moveTo(nodeId);
            packetFeedback.setText(result);
            packetFeedback.setTextFill(result.startsWith("Router moving")
                ? Color.web("#34d399") : Color.web("#fbbf24"));
            if (result.startsWith("Router moving")) {
                packetMovingTo = nodeId;
            }
        } else {
            packetFeedback.setText("Use the forwarding-table choices for this switch frame.");
        }
        renderPacketTask(game);
        updatePacketDisplay(game);
    }

    private void answerPacketSwitch(PacketDeliveryGame game, String answer) {
        PacketDeliveryGame.ActionResult result = game.answerSwitchFrame(answer);
        audio.play(result.correct() ? AudioManager.Sfx.CORRECT : AudioManager.Sfx.WRONG);
        packetFeedback.setText(result.explanation());
        packetFeedback.setTextFill(result.correct()
            ? Color.web("#34d399") : Color.web("#fbbf24"));
        renderPacketTask(game);
        updatePacketDisplay(game);
    }

    private void updatePacketDisplay(PacketDeliveryGame game) {
        if (packetNetwork == null || packetHud == null) {
            return;
        }
        Label marker = findPacketMarker();
        if (marker == null) {
            marker = text("●", 22, Color.web("#fbbf24"));
            marker.setId("packet-router-marker");
            packetNetwork.getChildren().add(marker);
        }
        if (game.routerMoving() && packetMovingTo != null) {
            PacketDeliveryGame.NetworkNode from = game.node(game.routerNode());
            PacketDeliveryGame.NetworkNode to = game.node(packetMovingTo);
            double[] a = packetPoint(from);
            double[] b = packetPoint(to);
            marker.setLayoutX(a[0] + (b[0] - a[0]) * game.edgeProgress() - 8);
            marker.setLayoutY(a[1] + (b[1] - a[1]) * game.edgeProgress() - 8);
        } else {
            packetMovingTo = null;
            double[] point = packetPoint(game.node(game.routerNode()));
            marker.setLayoutX(point[0] - 8);
            marker.setLayoutY(point[1] - 13);
        }
        packetHud.setText("TASK  " + (game.missionTaskIndex() + 1) + "/" + game.missionTaskCount()
            + "   ·   DELIVERED  " + game.deliveredPackets()
            + "   ·   LOST  " + game.lostPackets()
            + "   ·   PACKET TIMER  " + String.format("%.0fs", game.packetTimeRemaining())
            + "   ·   SCORE  " + game.missionScore()
            + "   ·   ROUTER  " + game.routerNode());
    }

    private Label findPacketMarker() {
        for (Node node : packetNetwork.getChildren()) {
            if (node instanceof Label label && "packet-router-marker".equals(label.getId())) {
                return label;
            }
        }
        return null;
    }

    private void updatePacketDelivery(PacketDeliveryGame game, double dt) {
        game.tick(dt);
        if (packetLastTaskIndex != game.missionTaskIndex()) {
            renderPacketTask(game);
        }
        updatePacketDisplay(game);
        if (game.missionComplete()) {
            showSpecializedResults(true, game.missionScore(),
                "PACKETS DELIVERED  " + game.deliveredPackets() + "   ·   LOST  " + game.lostPackets()
                    + "   ·   ROUTE MISTAKES  " + game.routeMistakes(),
                game.levelInfo().lesson());
        } else if (game.missionFailed()) {
            showSpecializedResults(false, game.missionScore(),
                "PACKETS DELIVERED  " + game.deliveredPackets() + "   ·   LOST  " + game.lostPackets()
                    + "   ·   ROUTE MISTAKES  " + game.routeMistakes(),
                game.levelInfo().lesson());
        }
    }

    private void showPasswordMaster(PasswordMasterGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(18, 38, 18, 38));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(10);
        center.setAlignment(Pos.CENTER);
        center.setMaxWidth(850);
        center.setPadding(new Insets(18));
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("PASSWORD MASTER  ·  CLASSIFY, BUILD, DECODE, AND REASON ABOUT SECURITY", 13, CYAN),
            text("Use fictional examples only. Answers are checked in memory and never saved as passwords.",
                10, MUTED));
        passwordPrompt = text("", 18, TEXT);
        passwordChallenge = new VBox(8);
        passwordChallenge.setAlignment(Pos.CENTER);
        passwordFeedback = text("", 12, MUTED);
        passwordStrength = text("", 11, Color.web("#34d399"));
        passwordAnswer = new TextField();
        passwordAnswer.setPromptText("Enter a fictional answer");
        passwordAnswer.setMaxWidth(520);
        passwordAnswer.setStyle(controlStyle());
        passwordAnswer.textProperty().addListener((observable, oldValue, newValue) -> {
            if (activeGame instanceof PasswordMasterGame password
                && !password.mechanics().finished()
                && !password.mechanics().resolved()
                && password.mechanics().currentPuzzle().type() == 'B') {
                PasswordMasterMechanics.Strength strength = PasswordMasterMechanics.analyze(newValue);
                passwordStrength.setText(strength.label() + "  ·  " + String.join("; ", strength.issues()));
            }
        });
        center.getChildren().addAll(passwordPrompt, passwordChallenge, passwordAnswer,
            passwordStrength, passwordFeedback);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        renderPasswordChallenge(game);
    }

    private void renderPasswordChallenge(PasswordMasterGame game) {
        PasswordMasterMechanics.Session session = game.mechanics();
        if (session.finished()) {
            int score = session.score() + session.completeBonus();
            showSpecializedResults(true, score,
                "PUZZLES  " + session.index() + "/" + PasswordMasterMechanics.challengeCount(game.level())
                    + "   ·   HINTS  " + session.totalHints()
                    + "   ·   COMPLETION BONUS  " + session.completeBonus(),
                game.levelInfo().lesson());
            return;
        }
        PasswordMasterMechanics.Puzzle puzzle = session.currentPuzzle();
        passwordPrompt.setText("PUZZLE " + (session.index() + 1) + "  ·  " + puzzle.prompt());
        passwordChallenge.getChildren().clear();
        passwordAnswer.setVisible(puzzle.type() == 'B' || puzzle.type() == 'C');
        passwordAnswer.setManaged(passwordAnswer.isVisible());
        passwordAnswer.setDisable(session.resolved());
        passwordAnswer.setText("");
        passwordStrength.setText("");
        if (puzzle.type() == 'B') {
            passwordChallenge.getChildren().add(text("REQUIREMENTS", 10, CYAN));
            PasswordMasterMechanics.checkRequirements("", game.level(), game.difficulty()).stream()
                .forEach(requirement -> passwordChallenge.getChildren().add(text("•  "
                    + requirement.text(), 11, MUTED)));
        } else if (puzzle.type() == 'C') {
            puzzle.clues().forEach(clue -> passwordChallenge.getChildren().add(text("•  " + clue, 12, TEXT)));
            passwordAnswer.setPromptText("Enter the code");
        } else {
            passwordAnswer.setPromptText("Enter a fictional answer");
            for (String choice : puzzle.choices()) {
                passwordChallenge.getChildren().add(neonButton(choice, game.definition().accent(),
                    () -> submitPasswordAnswer(game, choice)));
            }
        }
        if (session.resolved()) {
            passwordChallenge.getChildren().add(neonButton("CONTINUE", "#3b82f6", () -> {
                session.advance();
                passwordFeedback.setText("");
                renderPasswordChallenge(game);
            }));
        } else {
            if (puzzle.type() == 'B' || puzzle.type() == 'C') {
                passwordChallenge.getChildren().add(neonButton("CHECK ANSWER", game.definition().accent(),
                    () -> submitPasswordAnswer(game, passwordAnswer.getText())));
            }
            HBox actions = new HBox(8,
                neonButton("HINT  (-" + 15 + ")", "#fbbf24", () -> {
                    passwordFeedback.setText(session.hint());
                    passwordFeedback.setTextFill(Color.web("#fbbf24"));
                }));
            actions.setAlignment(Pos.CENTER);
            passwordChallenge.getChildren().add(actions);
        }
        passwordChallenge.getChildren().add(text("SCORE  " + session.score()
            + "   ·   TRIES  " + session.triesRemaining(), 11, MUTED));
    }

    private void submitPasswordAnswer(PasswordMasterGame game, String answer) {
        PasswordMasterMechanics.Session session = game.mechanics();
        PasswordMasterMechanics.Turn turn = session.submit(answer);
        audio.play(turn.correct() ? AudioManager.Sfx.CORRECT : AudioManager.Sfx.WRONG);
        passwordAnswer.clear();
        passwordFeedback.setText(turn.feedback()
            + (turn.revealedAnswer().isBlank() ? "" : "  Answer: " + turn.revealedAnswer()));
        passwordFeedback.setTextFill(turn.correct()
            ? Color.web("#34d399") : Color.web("#ff4d5e"));
        renderPasswordChallenge(game);
    }

    private void showJavaDebugger(JavaDebuggerGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(16, 36, 16, 36));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(8);
        center.setAlignment(Pos.CENTER);
        center.setMaxWidth(900);
        center.setPadding(new Insets(16));
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("JAVA DEBUGGER  ·  FIX THE SOURCE, THEN RUN STATIC VALIDATION", 14, CYAN),
            text("Static fix checks only — submitted code is never compiled or executed.", 11, Color.web("#fbbf24")));
        debuggerFeedback = text("", 12, MUTED);
        debuggerEditor = new TextArea(game.mechanics().editor().text());
        debuggerEditor.setPrefColumnCount(72);
        debuggerEditor.setPrefRowCount(12);
        debuggerEditor.setWrapText(false);
        debuggerEditor.setStyle("-fx-control-inner-background: #08142f; -fx-text-fill: #f5f8ff;"
            + "-fx-font-family: 'Consolas'; -fx-font-size: 13px;");
        debuggerEditor.textProperty().addListener((observable, oldValue, newValue) ->
            game.mechanics().editor().setText(newValue));
        center.getChildren().addAll(debuggerEditor, debuggerFeedback);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        renderDebuggerActions(game, center);
    }

    private void renderDebuggerActions(JavaDebuggerGame game, VBox center) {
        center.getChildren().removeIf(node -> "debugger-actions".equals(node.getId()));
        JavaDebuggerMechanics.Session session = game.mechanics();
        if (session.finished()) {
            int score = session.score() + session.completionBonus();
            showSpecializedResults(true, score,
                "FIXES VERIFIED  " + debuggerSolved + "/" + JavaDebuggerMechanics.challengeCount(game.level())
                    + "   ·   HINTS  " + session.hintsUsed()
                    + "   ·   COMPLETION BONUS  " + session.completionBonus(),
                game.levelInfo().lesson());
            return;
        }
        JavaDebuggerMechanics.Challenge challenge = session.currentChallenge();
        VBox actions = new VBox(6);
        actions.setId("debugger-actions");
        actions.setAlignment(Pos.CENTER);
        actions.getChildren().add(text("CHALLENGE " + (session.index() + 1) + "/"
            + JavaDebuggerMechanics.challengeCount(game.level())
            + "  ·  " + challenge.title() + "  ·  " + challenge.task(), 12, TEXT));
        if (!session.resolved()) {
            HBox buttons = new HBox(8,
                neonButton("STATIC CHECK", game.definition().accent(), () -> runDebuggerCheck(game, center)),
                neonButton("HINT", "#fbbf24", () -> {
                    debuggerFeedback.setText(session.hint());
                    debuggerFeedback.setTextFill(Color.web("#fbbf24"));
                }));
            if (session.canGiveUp()) {
                buttons.getChildren().add(neonButton("REVEAL FIX", "#ff4d5e", () -> {
                    String solution = session.giveUp();
                    session.editor().setText(solution);
                    debuggerEditor.setText(solution);
                    debuggerFeedback.setText("Solution revealed after the required attempts. "
                        + challenge.expected());
                    debuggerFeedback.setTextFill(Color.web("#fbbf24"));
                    renderDebuggerActions(game, center);
                }));
            }
            actions.getChildren().add(buttons);
        }
        if (session.resolved()) {
            actions.getChildren().add(neonButton("NEXT CHALLENGE", "#3b82f6", () -> {
                session.advance();
                debuggerFeedback.setText("");
                debuggerEditor.setText(session.finished() ? "" : session.editor().text());
                renderDebuggerActions(game, center);
            }));
        }
        actions.getChildren().add(text("SCORE  " + session.score() + "   ·   ATTEMPTS  "
            + session.attempts(), 10, MUTED));
        center.getChildren().add(actions);
    }

    private void runDebuggerCheck(JavaDebuggerGame game, VBox center) {
        JavaDebuggerMechanics.Session session = game.mechanics();
        if (session.resolved()) {
            return;
        }
        session.editor().setText(debuggerEditor.getText());
        JavaDebuggerMechanics.RunResult result = session.run();
        if (result.passed()) {
            debuggerSolved++;
            debuggerFeedback.setText(result.message() + "\nExpected output:\n" + result.output());
            debuggerFeedback.setTextFill(Color.web("#34d399"));
        } else {
            debuggerFeedback.setText(result.message());
            debuggerFeedback.setTextFill(Color.web("#ff4d5e"));
        }
        renderDebuggerActions(game, center);
    }

    private void showTyping(ItWordRainGame game, String feedbackText) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(24, 54, 24, 54));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(18);
        center.setAlignment(Pos.CENTER);
        center.setPadding(new Insets(24));
        center.setMaxWidth(780);
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("DATA STORM  ·  TYPE EACH FALLING TERM BEFORE IT HITS THE SERVER FLOOR",
                14, CYAN));
        typingTrack = new Pane();
        typingTrack.setPrefSize(680, 250);
        typingTrack.setMinSize(680, 250);
        typingTrack.setMaxSize(680, 250);
        typingTrack.setStyle("-fx-background-color: rgba(3,10,33,0.96);"
            + "-fx-border-color: " + definition.accent() + "; -fx-border-radius: 6;"
            + " -fx-background-radius: 6;");
        Region floor = new Region();
        floor.setLayoutX(12);
        floor.setLayoutY(218);
        floor.setPrefSize(656, 3);
        floor.setStyle("-fx-background-color: #ff4d5e;");
        Label floorLabel = text("SERVER FLOOR", 9, Color.web("#ff4d5e"));
        floorLabel.setLayoutX(14);
        floorLabel.setLayoutY(224);
        typingTrack.getChildren().setAll(floor, floorLabel);
        typingWordNodes.clear();
        center.getChildren().add(typingTrack);
        TextField input = new TextField();
        input.setPromptText("Type the falling IT words here");
        input.setMaxWidth(540);
        input.setStyle(controlStyle() + "-fx-font-size: 16px;");
        input.setOnKeyTyped(event -> {
            for (char character : event.getCharacter().toCharArray()) {
                WordRainEngine.TypeResult result = game.typeChar(character);
                if (!result.feedback().isBlank()) {
                    typingFeedback.setText(result.feedback());
                    typingFeedback.setTextFill(result.accepted()
                        ? Color.web("#34d399") : Color.web("#ff4d5e"));
                }
            }
            input.clear();
            event.consume();
            updateTypingDisplay(game);
            if (game.finished()) {
                showResults();
            }
        });
        input.setOnKeyPressed(event -> {
            if (event.getCode() == KeyCode.BACK_SPACE) {
                game.backspace();
                input.clear();
                updateTypingDisplay(game);
                event.consume();
            }
        });
        typingPrefix = text("TYPE: ", 14, TEXT);
        typingStats = text("", 12, MUTED);
        typingFeedback = text(feedbackText == null ? "Type the words as they fall."
            : feedbackText, 11, MUTED);
        center.getChildren().addAll(input, typingPrefix, typingFeedback, typingStats);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        updateTypingDisplay(game);
        input.requestFocus();
    }

    private void updateTypingDisplay(ItWordRainGame game) {
        if (typingTrack == null || typingPrefix == null || typingStats == null) {
            return;
        }
        typingPrefix.setText("TYPE: " + game.typedPrefix());
        typingStats.setText("WORDS  " + game.completedWords() + "/" + game.questionCount()
            + "    LIVES  " + game.lives() + "    SCORE  " + game.levelScore()
            + "    ACCURACY  " + String.format("%.0f%%", game.typingAccuracy())
            + "    WPM  " + String.format("%.0f", game.wordsPerMinute()));
        Set<Integer> visible = new HashSet<>();
        for (WordRainEngine.FallingWord word : game.activeWords()) {
            visible.add(word.id());
            Label node = typingWordNodes.computeIfAbsent(word.id(), id -> {
                Label label = text(word.text(), 13, TEXT);
                label.setPadding(new Insets(4, 8, 4, 8));
                String color = switch (word.wordClass()) {
                    case SHORT -> "#22d3ee";
                    case MEDIUM -> "#3b82f6";
                    case LONG -> "#a855f7";
                };
                label.setStyle("-fx-background-color: rgba(15,31,69,0.96);"
                    + "-fx-border-color: " + color
                    + "; -fx-border-radius: 4; -fx-background-radius: 4;");
                typingTrack.getChildren().add(label);
                return label;
            });
            node.setText(word.text());
            node.setLayoutX(Math.max(8, Math.min(600, (word.x() + 0.8) * 370)));
            node.setLayoutY(Math.max(8, Math.min(192,
                (0.33 - word.y()) / 0.59 * 200)));
        }
        typingWordNodes.entrySet().removeIf(entry -> {
            if (visible.contains(entry.getKey())) {
                return false;
            }
            typingTrack.getChildren().remove(entry.getValue());
            return true;
        });
    }

    private void showRunner(CodeRunnerGame game) {
        GameDefinition definition = game.definition();
        BorderPane page = new BorderPane();
        page.setPadding(new Insets(24, 54, 24, 54));
        page.setTop(gameHeader(definition, game.level()));
        VBox center = new VBox(18);
        center.setAlignment(Pos.CENTER);
        center.setPadding(new Insets(24));
        center.setMaxWidth(760);
        center.setStyle(panelStyle(definition.accent()));
        center.getChildren().addAll(
            text("RUN TO THE FINISH GATE", 22, Color.web(definition.accent())),
            text("Use A / D or LEFT / RIGHT to move. Hold SPACE to jump.", 13, TEXT),
            text("Avoid the red hazard blocks. Collect the glowing data cubes.", 12, MUTED));

        StackPane track = new StackPane();
        track.setPrefHeight(190);
        track.setMaxWidth(680);
        track.setStyle("-fx-background-color: rgba(3, 10, 33, 0.88); -fx-border-color: "
            + definition.accent() + "; -fx-border-radius: 8; -fx-background-radius: 8;");
        Region ground = new Region();
        ground.setPrefHeight(8);
        ground.setMaxWidth(620);
        ground.setStyle("-fx-background-color: #3b82f6;");
        StackPane.setAlignment(ground, Pos.BOTTOM_CENTER);
        runnerAvatar = neonBox(22, 32, 18, 0, 0, 0, "#22d3ee", 0.95);
        StackPane.setAlignment(runnerAvatar, Pos.BOTTOM_LEFT);
        StackPane.setMargin(runnerAvatar, new Insets(0, 0, 12, 22));
        Label gate = text("GATE", 11, Color.web("#34d399"));
        StackPane.setAlignment(gate, Pos.BOTTOM_RIGHT);
        StackPane.setMargin(gate, new Insets(0, 18, 12, 0));
        track.getChildren().addAll(ground, runnerAvatar, gate);
        center.getChildren().add(track);
        runnerLabel = text("", 13, MUTED);
        center.getChildren().add(runnerLabel);
        HBox actions = new HBox(12,
            neonButton("LEFT", definition.accent(), () -> nudgeRunner(-1)),
            neonButton("JUMP", "#fbbf24", this::jumpRunner),
            neonButton("RIGHT", definition.accent(), () -> nudgeRunner(1)));
        actions.setAlignment(Pos.CENTER);
        center.getChildren().add(actions);
        page.setCenter(center);
        page.setBottom(gameFooter());
        setScreen(page);
        updateRunnerDisplay(game);
    }

    private void nudgeRunner(int direction) {
        if (activeGame instanceof CodeRunnerGame game) {
            game.step(0.18, direction, false);
            updateRunnerDisplay(game);
            if (game.finished()) {
                showResults();
            }
        }
    }

    private void jumpRunner() {
        if (activeGame instanceof CodeRunnerGame game) {
            game.step(0.02, 0, true);
            updateRunnerDisplay(game);
        }
    }

    private void updateRunnerDisplay(CodeRunnerGame game) {
        if (runnerAvatar != null) {
            runnerAvatar.setTranslateX(game.progress() * 5.85);
            runnerAvatar.setTranslateY(-game.height() * 12);
        }
        if (runnerWorldAvatar != null) {
            runnerWorldAvatar.setTranslateX(-390 + game.progress() * 7.8);
            runnerWorldAvatar.setTranslateY(170 - game.height() * 18);
        }
        if (runnerLabel != null) {
            runnerLabel.setText(String.format("PROGRESS %d%%   ITEMS %d   LIVES %d   SCORE %d",
                (int) game.progress(), game.collectedCount(), game.lives(), game.levelScore()));
        }
    }

    private HBox gameHeader(GameDefinition definition, int level) {
        Label heading = text(definition.title() + "  /  " + definition.levels().get(level - 1).name(),
            17, Color.web(definition.accent()));
        timerLabel = text("", 13, Color.web("#fbbf24"));
        HBox header = new HBox(16, heading, spacer(), timerLabel,
            neonButton("PAUSE  /  ESC", "#a855f7", this::showPause));
        header.setAlignment(Pos.CENTER_LEFT);
        header.setPadding(new Insets(0, 0, 20, 0));
        return header;
    }

    private HBox gameFooter() {
        HBox footer = new HBox(12,
            neonButton("RETURN TO LEVELS", "#a855f7",
                () -> showGameOverview(activeGame.definition())),
            spacer(),
            text("IT ARCADE  ·  LEARN BY PLAYING", 10, MUTED));
        footer.setAlignment(Pos.CENTER_LEFT);
        footer.setPadding(new Insets(18, 0, 0, 0));
        return footer;
    }

    private void showPause() {
        if (activeGame == null) {
            return;
        }
        accountFormVisible = false;
        stopGameLoop();
        inGameplay = false;
        VBox pause = pageColumn();
        pause.setAlignment(Pos.CENTER);
        pause.getChildren().addAll(text("MISSION PAUSED", 28, CYAN),
            text("Your level progress is ready when you are.", 13, MUTED));
        if (activeGame instanceof BugHunterGame) {
            pause.getChildren().add(neonButton("BUG HUNTER SETTINGS", "#22d3ee",
                this::showBugHunterSettings));
        }
        pause.getChildren().addAll(
            neonButton("RESUME", activeGame.definition().accent(), this::resumeGame),
            neonButton("RESTART LEVEL", "#fbbf24", () -> startLevel(activeGame.definition(), activeGame.level())),
            neonButton(audio.isMuted() ? "UNMUTE SOUND" : "MUTE SOUND", "#22d3ee", () -> {
                audio.toggleMute();
                showPause();
            }),
            neonButton("RETURN TO ARCADE", "#a855f7", this::showMainMenu));
        setScreen(pause);
    }

    private void showBugHunterSettings() {
        stopGameLoop();
        inGameplay = false;
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        page.setMaxWidth(620);
        page.getChildren().addAll(
            text("BUG HUNTER SETTINGS", 28, CYAN),
            text("Adjust and save camera controls for this game.", 13, MUTED));

        Slider horizontal = settingsSlider(0.05, 1.0, hunterSettings.horizontalSensitivity(), 0.05);
        Slider vertical = settingsSlider(0.05, 1.0, hunterSettings.verticalSensitivity(), 0.05);
        Slider distance = settingsSlider(150, 330, hunterSettings.tppDistance(), 10);
        Slider smoothing = settingsSlider(2, 15, hunterSettings.cameraSmoothing(), 1);
        Slider eyeHeight = settingsSlider(40, 70, hunterSettings.fppHeight(), 1);
        Label horizontalValue = settingValue(horizontal, "%.2f");
        Label verticalValue = settingValue(vertical, "%.2f");
        Label distanceValue = settingValue(distance, "%.0f");
        Label smoothingValue = settingValue(smoothing, "%.0f");
        Label eyeHeightValue = settingValue(eyeHeight, "%.0f");
        horizontal.valueProperty().addListener((obs, oldValue, newValue) ->
            horizontalValue.setText(String.format("%.2f", newValue.doubleValue())));
        vertical.valueProperty().addListener((obs, oldValue, newValue) ->
            verticalValue.setText(String.format("%.2f", newValue.doubleValue())));
        distance.valueProperty().addListener((obs, oldValue, newValue) ->
            distanceValue.setText(String.format("%.0f", newValue.doubleValue())));
        smoothing.valueProperty().addListener((obs, oldValue, newValue) ->
            smoothingValue.setText(String.format("%.0f", newValue.doubleValue())));
        eyeHeight.valueProperty().addListener((obs, oldValue, newValue) ->
            eyeHeightValue.setText(String.format("%.0f", newValue.doubleValue())));

        ComboBox<BugHunter3DScene.CameraMode> cameraMode = new ComboBox<>();
        cameraMode.getItems().setAll(BugHunter3DScene.CameraMode.values());
        cameraMode.getSelectionModel().select(hunterSettings.defaultCameraMode());
        cameraMode.setStyle(controlStyle());
        Label error = text("", 12, Color.web("#ff4d5e"));
        Button save = neonButton("SAVE SETTINGS", "#22d3ee", () -> {
            try {
                hunterSettings.setHorizontalSensitivity(horizontal.getValue());
                hunterSettings.setVerticalSensitivity(vertical.getValue());
                hunterSettings.setTppDistance(distance.getValue());
                hunterSettings.setCameraSmoothing(smoothing.getValue());
                hunterSettings.setFppHeight(eyeHeight.getValue());
                hunterSettings.setDefaultCameraMode(cameraMode.getValue());
                hunterSettings.save(dataDirectory.resolve("bug-hunter-settings.properties"));
                if (hunterScene != null) {
                    hunterScene.applySettings(hunterSettings);
                    hunterCameraToggle.setText(cameraModeLabel(hunterScene.cameraMode()));
                }
                showPause();
            } catch (IOException | IllegalArgumentException saveError) {
                error.setText("Settings could not be saved: " + saveError.getMessage());
            }
        });

        page.getChildren().addAll(
            settingRow("HORIZONTAL MOUSE SENSITIVITY", horizontal, horizontalValue),
            settingRow("VERTICAL MOUSE SENSITIVITY", vertical, verticalValue),
            settingRow("TPP CAMERA DISTANCE", distance, distanceValue),
            settingRow("CAMERA FOLLOW SMOOTHING", smoothing, smoothingValue),
            settingRow("FPP EYE HEIGHT", eyeHeight, eyeHeightValue),
            settingRow("DEFAULT CAMERA MODE", cameraMode, null),
            error, save,
            neonButton("CANCEL", "#a855f7", this::showPause));
        setScreen(page);
    }

    private static Slider settingsSlider(double min, double max, double value, double tick) {
        Slider slider = new Slider(min, max, value);
        slider.setShowTickMarks(true);
        slider.setMajorTickUnit(tick * 2);
        slider.setBlockIncrement(tick);
        slider.setMaxWidth(Double.MAX_VALUE);
        HBox.setHgrow(slider, Priority.ALWAYS);
        return slider;
    }

    private Label settingValue(Slider slider, String format) {
        Label value = text(String.format(format, slider.getValue()), 12, CYAN);
        value.setMinWidth(42);
        return value;
    }

    private HBox settingRow(String title, Node control, Label value) {
        Label label = text(title, 11, MUTED);
        label.setMinWidth(210);
        HBox row = value == null
            ? new HBox(12, label, spacer(), control)
            : new HBox(12, label, control, value);
        row.setAlignment(Pos.CENTER_LEFT);
        row.setPadding(new Insets(5, 12, 5, 12));
        row.setStyle(panelStyle("#3b82f6"));
        return row;
    }

    private void resumeGame() {
        showGameplay();
    }

    private void showResults() {
        stopGameLoop();
        inGameplay = false;
        if (activeGame == null || !activeGame.finished()) {
            return;
        }
        ArcadeGame.GameResult result = activeGame.result();
        audio.play(result.passed() ? AudioManager.Sfx.LEVEL_UP : AudioManager.Sfx.GAME_OVER);
        if (result.passed()) {
            try {
                profile.recordLevel(activeGame.definition().id(), activeGame.level(), result.score());
            } catch (IOException error) {
                showMessage("SAVE ERROR", error.getMessage(), this::showMainMenu);
                return;
            }
        }
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        String resultDetails;
        if (activeGame instanceof ItWordRainGame typing) {
            resultDetails = String.format("SCORE  %d   ·   WORDS  %d/%d   ·   MISSED  %d"
                + "   ·   ACCURACY  %.0f%%   ·   WPM  %.0f   ·   LIVES  %d",
                result.score(), typing.completedWords(), result.total(), typing.missedWords(),
                typing.typingAccuracy(), typing.wordsPerMinute(), result.livesRemaining());
        } else {
            resultDetails = "SCORE  " + result.score() + "   ·   CORRECT  " + result.correct()
                + "/" + result.total() + "   ·   LIVES  " + result.livesRemaining();
        }
        page.getChildren().addAll(
            text(result.passed() ? "LEVEL COMPLETE" : "MISSION FAILED", 30,
                result.passed() ? Color.web("#34d399") : Color.web("#ff4d5e")),
            text(activeGame.definition().title() + "  /  " + activeGame.levelInfo().name(), 18, TEXT),
            text(resultDetails, 15, Color.web("#fbbf24")),
            panelText("IT LESSON", result.lesson(), 13),
            result.passed() && activeGame.level() < 5
                ? neonButton("NEXT LEVEL", activeGame.definition().accent(),
                    () -> startLevel(activeGame.definition(), activeGame.level() + 1))
                : neonButton(result.passed() ? "REPLAY LEVEL" : "TRY AGAIN",
                    activeGame.definition().accent(),
                    () -> startLevel(activeGame.definition(), activeGame.level())),
            neonButton("LEVEL SELECT", "#3b82f6",
                () -> showGameOverview(activeGame.definition())),
            neonButton("RETURN TO ARCADE", "#a855f7", this::showMainMenu));
        setScreen(page);
    }

    private void showSpecializedResults(boolean passed, int score, String details, String lesson) {
        stopGameLoop();
        inGameplay = false;
        if (specializedResultShown || activeGame == null) {
            return;
        }
        specializedResultShown = true;
        int savedScore = Math.max(0, score);
        if (passed) {
            try {
                profile.recordLevel(activeGame.definition().id(), activeGame.level(), savedScore);
            } catch (IOException error) {
                showMessage("SAVE ERROR", error.getMessage(), this::showMainMenu);
                return;
            }
        }
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        page.getChildren().addAll(
            text(passed ? "LEVEL COMPLETE" : "MISSION FAILED", 30,
                passed ? Color.web("#34d399") : Color.web("#ff4d5e")),
            text(activeGame.definition().title() + "  /  " + activeGame.levelInfo().name(), 18, TEXT),
            text("SCORE  " + score + "   ·   " + details, 13, Color.web("#fbbf24")),
            panelText("IT LESSON", lesson, 13),
            passed && activeGame.level() < 5
                ? neonButton("NEXT LEVEL", activeGame.definition().accent(),
                    () -> startLevel(activeGame.definition(), activeGame.level() + 1))
                : neonButton(passed ? "REPLAY LEVEL" : "TRY AGAIN",
                    activeGame.definition().accent(),
                    () -> startLevel(activeGame.definition(), activeGame.level())),
            neonButton("LEVEL SELECT", "#3b82f6",
                () -> showGameOverview(activeGame.definition())),
            neonButton("RETURN TO ARCADE", "#a855f7", this::showMainMenu));
        setScreen(page);
    }

    private void startGameLoop() {
        stopGameLoop();
        previousFrame = 0;
        gameLoop = new AnimationTimer() {
            @Override
            public void handle(long now) {
                if (activeGame == null) {
                    stop();
                    return;
                }
                if (previousFrame == 0) {
                    previousFrame = now;
                    return;
                }
                double dt = Math.min(0.1, (now - previousFrame) / 1_000_000_000.0);
                previousFrame = now;
                if (arcade != null) {
                    arcade.update(dt);
                }
                if (activeGame instanceof BugHunterGame hunter) {
                    boolean moveForward = pressedKeys.contains(KeyCode.W)
                        || pressedKeys.contains(KeyCode.UP);
                    boolean moveBackward = pressedKeys.contains(KeyCode.S)
                        || pressedKeys.contains(KeyCode.DOWN);
                    double facingRadians = Math.toRadians(hunterFacing);
                    double strafe = ((pressedKeys.contains(KeyCode.D) ? 1 : 0)
                        - (pressedKeys.contains(KeyCode.A) ? 1 : 0)
                        + (pressedKeys.contains(KeyCode.RIGHT) ? 1 : 0)
                        - (pressedKeys.contains(KeyCode.LEFT) ? 1 : 0)) * 2.6 * dt;
                    double forward = ((moveForward ? 1 : 0) - (moveBackward ? 1 : 0))
                        * 2.6 * dt;
                    hunterX = Math.max(-6.9, Math.min(6.9,
                        hunterX + Math.sin(facingRadians) * forward
                            + Math.cos(facingRadians) * strafe));
                    hunterZ = Math.max(-5.1, Math.min(5.1,
                        hunterZ + Math.cos(facingRadians) * forward
                            - Math.sin(facingRadians) * strafe));

                    if (hunterScene != null) {
                        hunterScene.setPlayerFacing(hunterFacing);
                        hunterScene.setPlayerPosition(hunterX, hunterZ);
                    }
                    updateBugHunter(hunter, dt);
                    return;
                }
                if (activeGame instanceof PhishingDetectiveGame phishing) {
                    boolean timedOut = phishing.tick(dt);
                    if (phishingTimer != null && phishing.difficulty() == 2) {
                        phishingTimer.setText(String.format("EMAIL TIMER  %02d:%02d",
                            (int) phishing.currentRound().timeLeft() / 60,
                            (int) phishing.currentRound().timeLeft() % 60));
                    }
                    if (timedOut) {
                        phishingFeedback.setText("Time expired. This message was marked as unclassified.");
                        phishingFeedback.setTextFill(Color.web("#ff4d5e"));
                        renderPhishingRound(phishing);
                    }
                    if (phishing.finished()) {
                        finishPhishing(phishing);
                    }
                    return;
                }
                if (activeGame instanceof HardwareHeroGame) {
                    if (timerLabel != null) {
                        timerLabel.setText("HARDWARE LAB  ·  SCORE "
                            + ((HardwareHeroGame) activeGame).levelScore());
                    }
                    return;
                }
                if (activeGame instanceof DigitalShieldGame shield) {
                    updateDigitalShield(shield, dt);
                    return;
                }
                if (activeGame instanceof PacketDeliveryGame packet) {
                    updatePacketDelivery(packet, dt);
                    return;
                }
                if (activeGame instanceof PasswordMasterGame password) {
                    if (timerLabel != null) {
                        timerLabel.setText("PUZZLE "
                            + Math.min(password.mechanics().index() + 1,
                                PasswordMasterMechanics.challengeCount(password.level()))
                            + "/" + PasswordMasterMechanics.challengeCount(password.level())
                            + "  ·  SCORE " + password.mechanics().score());
                    }
                    return;
                }
                if (activeGame instanceof JavaDebuggerGame debugger) {
                    if (timerLabel != null) {
                        timerLabel.setText("CHALLENGE "
                            + Math.min(debugger.mechanics().index() + 1,
                                JavaDebuggerMechanics.challengeCount(debugger.level()))
                            + "/" + JavaDebuggerMechanics.challengeCount(debugger.level())
                            + "  ·  SCORE " + debugger.mechanics().score());
                    }
                    return;
                }
                if (activeGame.advanceTime(dt)) {
                    showResults();
                    return;
                }
                if (activeGame instanceof ItWordRainGame typing) {
                    typing.tickRain(dt);
                    updateTypingDisplay(typing);
                    if (typing.finished()) {
                        showResults();
                        return;
                    }
                }
                if (activeGame instanceof CodeRunnerGame runner) {
                    int direction = (pressedKeys.contains(KeyCode.D) || pressedKeys.contains(KeyCode.RIGHT) ? 1 : 0)
                        - (pressedKeys.contains(KeyCode.A) || pressedKeys.contains(KeyCode.LEFT) ? 1 : 0);
                    runner.step(dt, direction, pressedKeys.contains(KeyCode.SPACE));
                    updateRunnerDisplay(runner);
                    if (runner.finished()) {
                        showResults();
                        return;
                    }
                }
                if (timerLabel != null) {
                    int remaining = Math.max(0,
                        activeGame.levelInfo().targetSeconds() - (int) activeGame.elapsedSeconds());
                    timerLabel.setText(String.format("TIME  %02d:%02d",
                        remaining / 60, remaining % 60));
                }
            }
        };
        gameLoop.start();
    }

    private void stopGameLoop() {
        if (gameLoop != null) {
            gameLoop.stop();
            gameLoop = null;
        }
        pressedKeys.clear();
    }

    private void onKeyPressed(KeyCode code) {
        if (code == KeyCode.ESCAPE) {
            if (inGameplay && activeGame != null && !activeGame.finished()) {
                showPause();
            } else if (activeGame != null) {
                showGameOverview(activeGame.definition());
            } else if (profile != null) {
                showMainMenu();
            }
            return;
        }
        pressedKeys.add(code);
    }

    private static boolean isHunterControlKey(KeyCode code) {
        return code == KeyCode.W || code == KeyCode.A || code == KeyCode.S || code == KeyCode.D
            || code == KeyCode.UP || code == KeyCode.DOWN
            || code == KeyCode.LEFT || code == KeyCode.RIGHT || code == KeyCode.SPACE
            || code == KeyCode.V;
    }

    private void handleHunterMousePressed(MouseEvent event) {
        if (!inGameplay || !(activeGame instanceof BugHunterGame) || hunterScene == null
            || !isInsideHunterViewport(event) || isHunterHudControl(event.getTarget())) {
            return;
        }
        if (event.getButton() == MouseButton.SECONDARY) {
            hunterRightMouseDragging = true;
            hunterMouseX = event.getScreenX();
            hunterMouseY = event.getScreenY();
            event.consume();
        } else if (event.getButton() == MouseButton.PRIMARY) {
            hunterScene.handleMousePressed(event);
        }
    }

    private void updateHunterMouseLook(MouseEvent event) {
        if (!hunterRightMouseDragging || hunterScene == null) {
            return;
        }
        double mouseX = event.getScreenX();
        double mouseY = event.getScreenY();
        hunterFacing = normalizeHunterYaw(hunterFacing + (mouseX - hunterMouseX)
            * hunterSettings.horizontalSensitivity());
        hunterPitch = Math.max(-55.0, Math.min(35.0,
            hunterPitch - (mouseY - hunterMouseY) * hunterSettings.verticalSensitivity()));
        hunterScene.setPlayerFacing(hunterFacing);
        hunterScene.setCameraPitch(hunterPitch);
        hunterMouseX = mouseX;
        hunterMouseY = mouseY;
    }

    private void updateHunterMouseLookIfActive(MouseEvent event) {
        if (inGameplay && activeGame instanceof BugHunterGame && hunterScene != null
            && hunterRightMouseDragging) {
            updateHunterMouseLook(event);
        }
    }

    private void handleHunterMouseScroll(ScrollEvent event) {
        if (inGameplay && activeGame instanceof BugHunterGame && hunterScene != null
            && isInsideHunterViewport(event) && !isHunterHudControl(event.getTarget())) {
            hunterScene.adjustThirdPersonDistance(event.getDeltaY());
            event.consume();
        }
    }

    private boolean isInsideHunterViewport(MouseEvent event) {
        if (hunterViewport == null || hunterViewport.getScene() == null) {
            return false;
        }
        javafx.geometry.Point2D point = hunterViewport.sceneToLocal(event.getSceneX(), event.getSceneY());
        return hunterViewport.contains(point.getX(), point.getY());
    }

    private boolean isInsideHunterViewport(ScrollEvent event) {
        if (hunterViewport == null || hunterViewport.getScene() == null) {
            return false;
        }
        javafx.geometry.Point2D point = hunterViewport.sceneToLocal(event.getSceneX(), event.getSceneY());
        return hunterViewport.contains(point.getX(), point.getY());
    }

    private static boolean isHunterHudControl(Object target) {
        Node node = target instanceof Node targetNode ? targetNode : null;
        while (node != null) {
            if (node instanceof javafx.scene.control.Control) {
                return true;
            }
            node = node.getParent();
        }
        return false;
    }

    private void toggleHunterCamera() {
        if (hunterScene == null) {
            return;
        }
        hunterScene.toggleCameraMode();
        hunterCameraToggle.setText(cameraModeLabel(hunterScene.cameraMode()));
    }

    private static String cameraModeLabel(BugHunter3DScene.CameraMode mode) {
        return "CAMERA: " + mode.name();
    }

    private void aimAtHunterTarget(HunterTarget target) {
        selectHunterTarget(target);
        hunterFacing = normalizeHunterYaw(Math.toDegrees(Math.atan2(
            target.x - hunterX, target.z - hunterZ)));
        double targetHeight = hunterScene.bugHeight(target);
        double horizontalDistance = Math.hypot(target.x - hunterX, target.z - hunterZ);
        hunterPitch = Math.toDegrees(Math.atan2(targetHeight
            - BugHunter3DScene.FPP_CAMERA_HEIGHT / BugHunter3DScene.ARENA_SCALE,
            horizontalDistance));
        hunterScene.setPlayerFacing(hunterFacing);
        hunterScene.setCameraPitch(hunterPitch);
    }

    private static double normalizeHunterYaw(double degrees) {
        return Math.IEEEremainder(degrees, 360.0);
    }

    private void fireHunterNet(BugHunterGame game) {
        if (!game.triggerNet()) {
            hunterHud.setText("Net is swinging or cooling down. Wait before firing again.");
            return;
        }
        if (hunterScene != null) {
            hunterScene.triggerRecoil();
        }
    }

    private void showAccountManagement() {
        if (activeSession == null) {
            showAccountForm(false, "Sign in or create an online account to continue.");
            return;
        }
        stopGameLoop();
        inGameplay = false;
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        page.getChildren().addAll(
            text("ONLINE PLAYER ACCOUNT", 28, CYAN),
            text("SIGNED IN AS  " + activeSession.username(), 15, Color.web("#34d399")),
            text("Your level progress and best scores sync with this account.", 12, MUTED));
        page.getChildren().addAll(
            neonButton("CREATE ANOTHER ACCOUNT", "#22d3ee",
                () -> showAccountForm(true, "Creating an account will switch this device to it.")),
            neonButton("SIGN IN / SWITCH ACCOUNT", "#3b82f6",
                () -> showAccountForm(false, "")),
            neonButton("RENAME ACCOUNT", "#fbbf24", this::showRenameForm),
            neonButton("CHANGE PASSWORD", "#a855f7", this::showPasswordForm),
            neonButton("DELETE CURRENT ACCOUNT", "#ff4d5e", this::confirmDeleteAccount),
            neonButton("LOG OUT", "#a855f7", this::logout),
            neonButton("BACK TO ARCADE", "#3b82f6", this::showMainMenu));
        setScreen(page);
    }

    private void showAccountForm(boolean register, String initialMessage) {
        accountFormVisible = true;
        stopGameLoop();
        inGameplay = false;
        if (cloudStatus != null) {
            cloudStatus.setVisible(false);
            cloudStatus.setManaged(false);
        }
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        TextField username = new TextField();
        username.setPromptText("Username (3-16 letters, numbers, _ or -)");
        username.setMaxWidth(420);
        username.setStyle(controlStyle());
        PasswordField password = new PasswordField();
        password.setPromptText("Password (8-128 characters)");
        password.setMaxWidth(420);
        password.setStyle(controlStyle());
        Label message = text(initialMessage, 12, MUTED);
        message.setWrapText(true);
        Button submit = neonButton(register ? "CREATE ACCOUNT" : "SIGN IN",
            register ? "#22d3ee" : "#3b82f6", () -> {});
        submit.setOnAction(event -> authenticateOnlineAccount(register, username.getText(),
            password.getText(), message, submit));
        page.getChildren().addAll(text(register ? "REGISTER PLAYER" : "SIGN IN", 28, CYAN),
            text("Progress is saved to your online account.", 12, MUTED),
            username, password, message, submit);
        if (profile == null) {
            page.getChildren().add(neonButton(register ? "BACK TO SIGN IN" : "CREATE NEW ACCOUNT",
                register ? "#a855f7" : "#22d3ee",
                () -> showAccountForm(!register, "")));
        }
        if (profile != null) {
            page.getChildren().add(neonButton("BACK", "#a855f7", this::showAccountManagement));
        }
        setScreen(page);
    }

    private void authenticateOnlineAccount(boolean register, String username, String password,
                                            Label message, Button submit) {
        submit.setDisable(true);
        message.setText("Connecting to the online account service...");
        message.setTextFill(MUTED);
        try {
            accountTasks.execute(() -> {
                try {
                    OnlineAccountClient.Session session = register
                        ? accountClient.register(username, password)
                        : accountClient.login(username, password);
                    Path progressFile = profileDirectory(session).resolve("arcade-progress.properties");
                    accountClient.syncProgress(session, progressFile);
                    Platform.runLater(() -> {
                        activeSession = session;
                        try {
                            loadActiveProfile();
                            showMainMenu();
                            setCloudStatus("ONLINE ACCOUNT CONNECTED", true);
                        } catch (IOException error) {
                            submit.setDisable(false);
                            message.setText("The account signed in, but local progress could not load: "
                                + error.getMessage());
                            message.setTextFill(Color.web("#ff4d5e"));
                        }
                    });
                } catch (IOException | InterruptedException error) {
                    if (error instanceof InterruptedException) {
                        Thread.currentThread().interrupt();
                    }
                    Platform.runLater(() -> {
                        submit.setDisable(false);
                        message.setText(error.getMessage());
                        message.setTextFill(Color.web("#ff4d5e"));
                    });
                }
            });
        } catch (RejectedExecutionException error) {
            submit.setDisable(false);
            message.setText("The account service is shutting down. Restart the arcade and try again.");
            message.setTextFill(Color.web("#ff4d5e"));
        }
    }

    private void showRenameForm() {
        showSingleFieldForm("RENAME ACCOUNT", "New username",
            (session, value) -> accountClient.rename(session, value),
            this::showAccountManagement, false);
    }

    private void showPasswordForm() {
        showSingleFieldForm("CHANGE PASSWORD", "New password (8-128 characters)",
            (session, value) -> {
                accountClient.changePassword(session, value);
                return session;
            }, this::showAccountManagement, true);
    }

    private void showSingleFieldForm(String title, String prompt, AccountUpdate update,
                                    Runnable done, boolean secret) {
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        TextField field = secret ? new PasswordField() : new TextField();
        field.setPromptText(prompt);
        field.setMaxWidth(420);
        field.setStyle(controlStyle());
        Label message = text("", 12, Color.web("#ff4d5e"));
        Button save = neonButton("SAVE", "#22d3ee", () -> {});
        save.setOnAction(event -> {
            save.setDisable(true);
            message.setText("Updating your online account...");
            message.setTextFill(MUTED);
            OnlineAccountClient.Session currentSession = activeSession;
            String value = field.getText();
            try {
                accountTasks.execute(() -> {
                    try {
                        OnlineAccountClient.Session updated = update.apply(currentSession, value);
                        Platform.runLater(() -> {
                            activeSession = updated;
                            done.run();
                        });
                    } catch (IOException | InterruptedException error) {
                        if (error instanceof InterruptedException) {
                            Thread.currentThread().interrupt();
                        }
                        Platform.runLater(() -> {
                            save.setDisable(false);
                            message.setText(error.getMessage());
                            message.setTextFill(Color.web("#ff4d5e"));
                        });
                    }
                });
            } catch (RejectedExecutionException error) {
                save.setDisable(false);
                message.setText("The account service is shutting down. Restart the arcade and try again.");
                message.setTextFill(Color.web("#ff4d5e"));
            }
        });
        page.getChildren().addAll(text(title, 28, CYAN), field, message, save,
            neonButton("CANCEL", "#a855f7", this::showAccountManagement));
        setScreen(page);
    }

    private void confirmDeleteAccount() {
        showMessage("DELETE ACCOUNT",
            "Delete this online account and its cloud progress? This cannot be undone.",
            () -> deleteOnlineAccount());
    }

    private void deleteOnlineAccount() {
        OnlineAccountClient.Session session = activeSession;
        if (session == null) {
            showAccountForm(false, "Sign in to manage an online account.");
            return;
        }
        cancelScheduledProgressSync();
        try {
            syncTasks.execute(() -> {
                try {
                    accountClient.deleteAccount(session);
                    try {
                        deleteLocalProfile(session);
                    } catch (IOException error) {
                        Platform.runLater(() -> {
                            activeSession = null;
                            profile = null;
                            showAccountForm(false, "Account deleted online; local cache cleanup failed: "
                                + error.getMessage());
                        });
                        return;
                    }
                    Platform.runLater(() -> {
                        activeSession = null;
                        profile = null;
                        showAccountForm(false, "Account and cloud progress deleted.");
                    });
                } catch (IOException | InterruptedException error) {
                    if (error instanceof InterruptedException) {
                        Thread.currentThread().interrupt();
                    }
                    Platform.runLater(() -> showMessage("ACCOUNT ERROR",
                        error.getMessage(), this::showAccountManagement));
                }
            });
        } catch (RejectedExecutionException error) {
            showMessage("ACCOUNT ERROR", "The account service is shutting down.",
                this::showAccountManagement);
        }
    }

    private void deleteLocalProfile(OnlineAccountClient.Session session) throws IOException {
        Path accountDirectory = profileDirectory(session).normalize();
        Path accountsDirectory = dataDirectory.resolve("accounts").normalize();
        if (!accountDirectory.startsWith(accountsDirectory) || !Files.exists(accountDirectory)) {
            return;
        }
        try (var paths = Files.walk(accountDirectory)) {
            for (Path path : paths.sorted(java.util.Comparator.reverseOrder()).toList()) {
                Files.deleteIfExists(path);
            }
        }
    }

    private void logout() {
        OnlineAccountClient.Session session = activeSession;
        if (session == null) {
            showAccountForm(false, "You are signed out.");
            return;
        }
        cancelScheduledProgressSync();
        try {
            syncTasks.execute(() -> {
                try {
                    Path progressFile = profileDirectory(session).resolve("arcade-progress.properties");
                    if (Files.isRegularFile(progressFile)) {
                        accountClient.uploadProgress(session, Files.readAllBytes(progressFile));
                    }
                    accountClient.logout(session);
                    Platform.runLater(() -> {
                        activeSession = null;
                        profile = null;
                        activeGame = null;
                        cloudStatus.setVisible(false);
                        cloudStatus.setManaged(false);
                        showAccountForm(false, "You are signed out.");
                    });
                } catch (IOException | InterruptedException error) {
                    if (error instanceof InterruptedException) {
                        Thread.currentThread().interrupt();
                    }
                    Platform.runLater(() -> showMessage("SIGN-OUT ERROR",
                        error.getMessage(), this::showAccountManagement));
                }
            });
        } catch (RejectedExecutionException error) {
            showMessage("SIGN-OUT ERROR", "The account service is shutting down.",
                this::showAccountManagement);
        }
    }

    @FunctionalInterface
    private interface AccountUpdate {
        OnlineAccountClient.Session apply(OnlineAccountClient.Session session, String value)
                throws IOException, InterruptedException;
    }

    private void showMessage(String title, String message, Runnable confirm) {
        VBox page = pageColumn();
        page.setAlignment(Pos.CENTER);
        Label body = text(message == null ? "An unexpected error occurred." : message, 14, TEXT);
        body.setWrapText(true);
        body.setMaxWidth(650);
        page.getChildren().addAll(text(title, 25, Color.web("#fbbf24")), body,
            neonButton("OK", "#22d3ee", confirm),
            neonButton("CANCEL", "#a855f7", this::showAccountManagement));
        setScreen(page);
    }

    private VBox pageColumn() {
        VBox page = new VBox(12);
        page.setAlignment(Pos.TOP_CENTER);
        page.setPadding(new Insets(25, 50, 25, 50));
        page.setMaxWidth(1050);
        page.setStyle("-fx-background-color: rgba(5, 11, 31, 0.89);");
        return page;
    }

    private void showScrollable(Node content) {
        javafx.scene.control.ScrollPane scroll = new javafx.scene.control.ScrollPane(content);
        scroll.setFitToWidth(true);
        scroll.setStyle("-fx-background: transparent; -fx-background-color: transparent;");
        setScreen(scroll);
    }

    private VBox panelText(String heading, String body, int size) {
        VBox panel = new VBox(6, text(heading, 11, CYAN));
        Label content = text(body, size, TEXT);
        content.setWrapText(true);
        content.setMaxWidth(900);
        panel.getChildren().add(content);
        panel.setPadding(new Insets(12, 16, 12, 16));
        panel.setStyle(panelStyle("#3b82f6"));
        return panel;
    }

    private Label text(String value, int size, Color color) {
        Label label = new Label(value);
        label.setTextFill(color);
        label.setWrapText(true);
        label.setStyle("-fx-font-family: 'Consolas'; -fx-font-size: " + size + "px;");
        return label;
    }

    private Button neonButton(String value, String accent, Runnable action) {
        Button button = new Button(value);
        button.setWrapText(true);
        button.setFocusTraversable(false);
        button.setStyle("-fx-background-color: rgba(15,31,69,0.94); -fx-text-fill: #f5f8ff;"
            + "-fx-border-color: " + accent + "; -fx-border-radius: 5; -fx-background-radius: 5;"
            + "-fx-padding: 9 14 9 14; -fx-font-family: 'Consolas'; -fx-font-size: 11px;"
            + "-fx-cursor: hand;");
        button.setOnMouseEntered(event -> button.setStyle(button.getStyle()
            + "-fx-effect: dropshadow(gaussian, " + accent + "88, 12, 0.3, 0, 0);"));
        button.setOnMouseExited(event -> button.setStyle("-fx-background-color: rgba(15,31,69,0.94);"
            + "-fx-text-fill: #f5f8ff; -fx-border-color: " + accent + "; -fx-border-radius: 5;"
            + " -fx-background-radius: 5; -fx-padding: 9 14 9 14; -fx-font-family: 'Consolas';"
            + " -fx-font-size: 11px; -fx-cursor: hand;"));
        button.setOnAction(event -> {
            audio.play(AudioManager.Sfx.CLICK);
            action.run();
        });
        return button;
    }

    private String panelStyle(String accent) {
        return "-fx-background-color: rgba(15,31,69,0.91); -fx-border-color: " + accent
            + "; -fx-border-width: 1; -fx-border-radius: 7; -fx-background-radius: 7;";
    }

    private String controlStyle() {
        return "-fx-background-color: rgba(10,21,54,0.98); -fx-text-fill: #f5f8ff;"
            + "-fx-prompt-text-fill: #8fa3cc; -fx-border-color: #22d3ee;"
            + "-fx-border-radius: 5; -fx-background-radius: 5; -fx-padding: 10;";
    }

    private Region spacer() {
        Region space = new Region();
        HBox.setHgrow(space, Priority.ALWAYS);
        return space;
    }

    private void resetWorld() {
        resetWorld("#22d3ee");
    }

    private void resetWorld(String accent) {
        if (world == null || background == null) {
            return;
        }
        world.getChildren().removeAll(gameDecorations);
        gameDecorations.clear();
        runnerAvatar = null;
        runnerWorldAvatar = null;
        runnerLabel = null;
        hunterScene = null;
        background.setFill(Color.web("#050b1f"));
        Color glow = Color.web(accent);
        for (int i = 0; i < 5; i++) {
            double x = (i - 2) * 145;
            Box pillar = new Box(18, 110 + (i % 2) * 30, 18);
            pillar.setMaterial(new PhongMaterial(Color.color(
                glow.getRed(), glow.getGreen(), glow.getBlue(), 0.62)));
            pillar.setTranslateX(x);
            pillar.setTranslateY(125);
            pillar.setTranslateZ(-35);
            gameDecorations.add(pillar);
        }
        GameEnvironments.decorate(activeGame == null ? "" : activeGame.definition().id(),
            accent, gameDecorations);
        if (activeGame instanceof CodeRunnerGame) {
            for (int i = 0; i < 5; i++) {
                Box platform = neonBox(115, 14, 54, -280 + i * 140, 215, 8,
                    i % 2 == 0 ? accent : "#3b82f6", 0.92);
                gameDecorations.add(platform);
            }
            for (int i = 0; i < 3; i++) {
                Box hazard = neonBox(24, 35, 26, -140 + i * 170, 170, 10,
                    "#ff4d5e", 0.95);
                gameDecorations.add(hazard);
            }
        }
        world.getChildren().addAll(gameDecorations);
    }

    private void resetWorld(String accent, boolean runner) {
        resetWorld(accent);
        if (runner) {
            runnerWorldAvatar = neonBox(28, 38, 24, -390, 170, 12, "#22d3ee", 0.98);
            world.getChildren().add(runnerWorldAvatar);
            gameDecorations.add(runnerWorldAvatar);
            for (int i = 0; i < 3; i++) {
                Box collectible = neonBox(18, 18, 18, -215 + i * 205, 120, 10,
                    "#fbbf24", 0.96);
                world.getChildren().add(collectible);
                gameDecorations.add(collectible);
            }
        }
    }

    private void showStartupError(Exception error) {
        Label message = text("Could not start IT ARCADE:\n" + error.getMessage(), 16,
            Color.web("#ff4d5e"));
        message.setMaxWidth(720);
        message.setPadding(new Insets(30));
        message.setStyle(panelStyle("#ff4d5e"));
        root = new StackPane(message);
        Scene scene = new Scene(root, 1000, 650, BG);
        stage.setScene(scene);
        stage.show();
    }

    @Override
    public void stop() {
        stopGameLoop();
    }

    public static void main(String[] args) {
        launch(args);
    }
}

import javafx.geometry.Point3D;
import javafx.scene.AmbientLight;
import javafx.scene.Cursor;
import javafx.scene.Group;
import javafx.scene.Node;
import javafx.scene.PerspectiveCamera;
import javafx.scene.PointLight;
import javafx.scene.SceneAntialiasing;
import javafx.scene.SubScene;
import javafx.scene.input.MouseButton;
import javafx.scene.input.MouseEvent;
import javafx.scene.paint.Color;
import javafx.scene.paint.PhongMaterial;
import javafx.scene.shape.Box;
import javafx.scene.shape.Cylinder;
import javafx.scene.shape.Rectangle;
import javafx.scene.shape.Sphere;
import javafx.scene.transform.Rotate;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Random;

final class BugHunter3DScene {

    enum CameraMode { FPP, TPP }

    static final double ARENA_SCALE = 54.0;
    static final double FLOOR_Y = 190.0;
    static final double ARENA_CENTER_Z = 120.0;
    static final double FPP_CAMERA_HEIGHT = 48.0;
    private static final double DEFAULT_TPP_CAMERA_HEIGHT = 112.0;
    private static final double DEFAULT_TPP_DISTANCE = 230.0;
    private static final double DEFAULT_CAMERA_SMOOTHING = 9.0;
    static final double FIELD_OF_VIEW = 48.0;
    private static final int PARTICLE_POOL_SIZE = 160;
    private static final int AMBIENT_MOTES_COUNT = 24;

    private final Group worldRoot = new Group();
    private final Group cityGroup = new Group();
    private final Group machineryGroup = new Group();
    private final Group arenaGroup = new Group();
    private final Group bugGroup = new Group();
    private final Group netGroup = new Group();
    private final Group scannerGroup = new Group();
    private final Group fragmentsGroup = new Group();
    private final Group motesGroup = new Group();
    private final Group particleParent = new Group();

    private final PerspectiveCamera camera;
    private final Rotate cameraYaw = new Rotate(0, Rotate.Y_AXIS);
    private final Rotate cameraPitch = new Rotate(-16, Rotate.X_AXIS);
    private final Rotate weaponYaw = new Rotate(0, Rotate.Y_AXIS);
    private final Rotate weaponPitch = new Rotate(-8, Rotate.X_AXIS);
    private final SubScene subScene;
    private final Random random = new Random();
    private final ParticlePool particles;
    private final Map<Object, BugModel> bugModels = new HashMap<>();
    private final List<CodeFragment3D> activeFragments = new ArrayList<>();
    private final List<AmbientMote> ambientMotes = new ArrayList<>();

    private final Group playerModel;
    private Box playerBody;
    private Sphere playerHead;
    private Box playerVisor;
    private Group scannerDevice;
    private Group weaponWorldGroup;
    private Box rightArm;
    private Sphere muzzleFlash;
    private PointLight muzzleLight;
    private PointLight playerLight;
    private PointLight keyLight;
    private PointLight rimLight;
    private PointLight fillLight;
    private PointLight reactorLight;

    private Group netMesh;
    private Box netBeam;
    private Box netTip;
    private Cylinder reactorPad;
    private Box reactorCore;
    private PhongMaterial reactorPadMat;

    private Cylinder scanBeam;
    private Torus scanPulseRing;
    private Group targetReticle;
    private Object currentTargetKey;

    private Group turbineBlades;
    private Group leftCoilRings;
    private Group rightCoilRings;

    private double playerFacing;
    private double playerFacingVisual;
    private double cameraPitchDegrees = -8.0;
    private double tppDistance = DEFAULT_TPP_DISTANCE;
    private double tppCameraHeight = DEFAULT_TPP_CAMERA_HEIGHT;
    private double cameraSmoothing = DEFAULT_CAMERA_SMOOTHING;
    private double fppCameraHeight = FPP_CAMERA_HEIGHT;
    private double cameraCurrentX;
    private double cameraCurrentY;
    private double cameraCurrentZ;
    private double cameraCurrentPitch = -8.0;
    private CameraMode cameraMode = CameraMode.TPP;
    private double playerX;
    private double playerZ;
    private double playerRecoilZ;
    private double shootingTimer;
    private double jumpHeight;
    private double jumpVelocity;
    private double playerSquash;
    private double playerIdleTime;
    private double netAnimTime;
    private boolean netVisible;
    private boolean reactorActive;
    private double reactorProgress;
    private double reactorPulse;

    private double glitchTimer;
    private double scanPulseProgress;
    private Runnable onFireRequested;

    BugHunter3DScene(double width, double height) {
        camera = new PerspectiveCamera(true);
        camera.setNearClip(1.0);
        camera.setFarClip(5000.0);
        camera.setFieldOfView(FIELD_OF_VIEW);
        camera.setTranslateX(0);
        camera.setTranslateY(FLOOR_Y - DEFAULT_TPP_CAMERA_HEIGHT);
        camera.setTranslateZ(ARENA_CENTER_Z);
        camera.getTransforms().setAll(cameraYaw, cameraPitch);
        cameraCurrentX = 0;
        cameraCurrentY = FLOOR_Y - DEFAULT_TPP_CAMERA_HEIGHT;
        cameraCurrentZ = ARENA_CENTER_Z - DEFAULT_TPP_DISTANCE;

        buildCitySkyline();
        buildMachinery();
        buildArena();
        buildLighting();
        playerModel = buildPlayer();
        weaponWorldGroup = new Group(scannerDevice);
        weaponWorldGroup.getTransforms().setAll(weaponYaw, weaponPitch);
        netMesh = buildNetMesh();
        netGroup.getChildren().add(netMesh);
        netMesh.setVisible(false);

        buildScannerBeam();
        buildAmbientMotes();

        worldRoot.getChildren().addAll(
                cityGroup,
                machineryGroup,
                arenaGroup,
                motesGroup,
                fragmentsGroup,
                bugGroup,
                playerModel,
                weaponWorldGroup,
                scannerGroup,
                netGroup,
                particleParent
        );

        subScene = new SubScene(worldRoot, width, height, true, SceneAntialiasing.BALANCED);
        subScene.setFill(Color.web("#050b1f"));
        subScene.setCamera(camera);
        subScene.setCursor(Cursor.CROSSHAIR);

        particles = new ParticlePool(particleParent, PARTICLE_POOL_SIZE, random);
    }

    SubScene subScene() {
        return subScene;
    }

    void setTargetKey(Object key) {
        this.currentTargetKey = key;
    }

    void setOnFireRequested(Runnable onFireRequested) {
        this.onFireRequested = onFireRequested;
    }

    CameraMode toggleCameraMode() {
        cameraMode = cameraMode == CameraMode.FPP ? CameraMode.TPP : CameraMode.FPP;
        return cameraMode;
    }

    CameraMode cameraMode() {
        return cameraMode;
    }

    double fppCameraHeight() {
        return fppCameraHeight;
    }

    void setCameraPitch(double degrees) {
        cameraPitchDegrees = Math.max(-55.0, Math.min(35.0, degrees));
    }

    void applySettings(BugHunterSettings settings) {
        tppDistance = settings.tppDistance();
        cameraSmoothing = settings.cameraSmoothing();
        fppCameraHeight = settings.fppHeight();
        cameraMode = settings.defaultCameraMode();
    }

    void adjustThirdPersonDistance(double deltaY) {
        if (cameraMode == CameraMode.TPP) {
            tppDistance = Math.max(150.0, Math.min(330.0, tppDistance - deltaY * 0.35));
        }
    }

    void handleMousePressed(MouseEvent event) {
        if (event.getButton() == MouseButton.SECONDARY) {
            event.consume();
            return;
        }
        if (event.getButton() != MouseButton.PRIMARY) {
            return;
        }

        Node pickedNode = event.getPickResult().getIntersectedNode();
        for (Map.Entry<Object, BugModel> entry : bugModels.entrySet()) {
            BugModel model = entry.getValue();
            if (isInsideNode(pickedNode, model.group)) {
                setTargetKey(entry.getKey());
                if (model.onSelect != null) {
                    model.onSelect.run();
                }
                flashBug(model);
                break;
            }
        }
        if (onFireRequested != null) {
            onFireRequested.run();
        }
        event.consume();
    }

    void jump() {
        if (jumpHeight <= 0 && jumpVelocity == 0) {
            jumpVelocity = 440;
        }
    }

    void update(double dt, double facingDegrees, BugHunterGame.NetState net) {
        updatePlayer(dt, facingDegrees);
        updateCamera(dt);
        updateWeapon(dt);
        updateNet(net, dt);
        updateReactorVisuals(dt);
        updateMachinery(dt);
        updateScannerBeam(dt);
        updateFragments(dt);
        updateAmbientMotes(dt);
        updateGlitchLighting(dt);
        particles.update(dt);
        animateBugModels(dt);
    }

    void setPlayerFacing(double degrees) {
        playerFacing = degrees;
    }

    void setPlayerPosition(double x, double z) {
        playerX = x * ARENA_SCALE;
        playerZ = z * ARENA_SCALE;
    }

    void addBug(Object key, String type, double x, double z) {
        addBug(key, type, x, z, null);
    }

    void addBug(Object key, String type, double x, double z, Runnable onSelect) {
        BugModel model = new BugModel(type, x, z);
        model.onSelect = onSelect;
        if (onSelect != null) {
            model.group.setOnMouseEntered(event -> {
                subScene.setCursor(Cursor.HAND);
                model.group.setScaleX(1.20);
                model.group.setScaleY(1.20);
                model.group.setScaleZ(1.20);
            });
            model.group.setOnMouseExited(event -> {
                subScene.setCursor(Cursor.CROSSHAIR);
                model.group.setScaleX(1.0);
                model.group.setScaleY(1.0);
                model.group.setScaleZ(1.0);
            });
        }
        bugModels.put(key, model);
        bugGroup.getChildren().add(model.group);
    }

    void updateBugPosition(Object key, double x, double z) {
        BugModel model = bugModels.get(key);
        if (model != null) {
            model.targetX = x * ARENA_SCALE;
            model.targetZ = ARENA_CENTER_Z + z * ARENA_SCALE;
        }
    }

    double bugHeight(Object key) {
        BugModel model = bugModels.get(key);
        return model == null ? 1.0 : (FLOOR_Y - model.group.getTranslateY()) / ARENA_SCALE;
    }

    void removeBug(Object key, boolean captured) {
        BugModel model = bugModels.remove(key);
        if (model == null) return;
        if (key == currentTargetKey) {
            currentTargetKey = null;
        }
        double wx = model.group.getTranslateX();
        double wy = model.group.getTranslateY() - 8;
        double wz = model.group.getTranslateZ();
        Color color = captured ? Color.web("#34d399") : Color.web("#ff4d5e");
        particles.burst(wx, wy, wz, color, captured ? 30 : 14);
        bugGroup.getChildren().remove(model.group);
    }

    void flashBug(BugModel model) {
        model.flashTimer = 0.22;
    }

    void triggerRecoil() {
        playerRecoilZ = -15.0;
        playerSquash = 1.28;
        shootingTimer = 0.24;
    }

    void triggerGlitch() {
        glitchTimer = 0.35;
        particles.burst(0, FLOOR_Y - 25, ARENA_CENTER_Z, Color.web("#ff2244"), 28);
    }

    void triggerCapture(double x, double z, String bugType) {
        double wx = x * ARENA_SCALE;
        double wy = FLOOR_Y - 35;
        double wz = ARENA_CENTER_Z + z * ARENA_SCALE;
        Color c = switch (bugType) {
            case "elite" -> Color.web("#a855f7");
            case "armored" -> Color.web("#f59e0b");
            case "hopper" -> Color.web("#ec4899");
            case "speed" -> Color.web("#eab308");
            default -> Color.web("#34d399");
        };
        particles.burst(wx, wy, wz, c, 35);
        particles.burst(wx, wy, wz, Color.WHITE, 15);
    }

    void spawnCodeFragment(double x, double z, String label) {
        CodeFragment3D fragment = new CodeFragment3D(x * ARENA_SCALE, FLOOR_Y - 35, ARENA_CENTER_Z + z * ARENA_SCALE, label);
        activeFragments.add(fragment);
        fragmentsGroup.getChildren().add(fragment.group);
    }

    void clearCodeFragments() {
        for (CodeFragment3D f : activeFragments) {
            fragmentsGroup.getChildren().remove(f.group);
        }
        activeFragments.clear();
    }

    void setReactorState(boolean active, double progress) {
        this.reactorActive = active;
        this.reactorProgress = progress;
    }

    void clearBugs() {
        bugModels.clear();
        bugGroup.getChildren().clear();
        currentTargetKey = null;
    }

    void burst(double x, double z, Color color, int count) {
        particles.burst(x * ARENA_SCALE, FLOOR_Y - 20, ARENA_CENTER_Z + z * ARENA_SCALE, color, count);
    }

    private void buildCitySkyline() {
        PhongMaterial cityMat = ProceduralTextures.material(ProceduralTextures.Kind.CITY_WINDOWS);
        double[][] towers = {
                {-520, 380, 80, 580},
                {-380, 320, 70, 640},
                {-240, 440, 95, 600},
                {-110, 350, 75, 690},
                {40, 420, 90, 620},
                {180, 310, 65, 670},
                {310, 460, 100, 590},
                {460, 360, 80, 650},
                {580, 400, 85, 620}
        };

        for (double[] t : towers) {
            double x = t[0];
            double height = t[1];
            double width = t[2];
            double z = t[3];

            Box tower = new Box(width, height, width);
            tower.setMaterial(cityMat);
            tower.setTranslateX(x);
            tower.setTranslateY(FLOOR_Y - height / 2);
            tower.setTranslateZ(z);

            Cylinder spire = new Cylinder(1.5, 45);
            spire.setMaterial(new PhongMaterial(Color.web("#38bdf8")));
            spire.setTranslateX(x);
            spire.setTranslateY(FLOOR_Y - height - 22);
            spire.setTranslateZ(z);

            Sphere beacon = new Sphere(3.5);
            PhongMaterial beaconMat = new PhongMaterial(x % 2 == 0 ? Color.web("#22d3ee") : Color.web("#f43f5e"));
            beaconMat.setSpecularColor(Color.WHITE);
            beacon.setMaterial(beaconMat);
            beacon.setTranslateX(x);
            beacon.setTranslateY(FLOOR_Y - height - 45);
            beacon.setTranslateZ(z);

            cityGroup.getChildren().addAll(tower, spire, beacon);
        }

        PhongMaterial transitMat = new PhongMaterial(Color.web("#22d3ee", 0.65));
        transitMat.setSpecularColor(Color.WHITE);
        Box lane1 = new Box(1400, 2, 2);
        lane1.setMaterial(transitMat);
        lane1.setTranslateY(FLOOR_Y - 140);
        lane1.setTranslateZ(520);

        Box lane2 = new Box(1400, 2, 2);
        lane2.setMaterial(new PhongMaterial(Color.web("#a855f7", 0.65)));
        lane2.setTranslateY(FLOOR_Y - 80);
        lane2.setTranslateZ(560);

        cityGroup.getChildren().addAll(lane1, lane2);
    }

    private void buildMachinery() {
        PhongMaterial metalMat = ProceduralTextures.material(ProceduralTextures.Kind.BRUSHED_METAL);

        leftCoilRings = new Group();
        Cylinder coilLeft = new Cylinder(20, 140);
        coilLeft.setMaterial(metalMat);
        coilLeft.setTranslateX(-385);
        coilLeft.setTranslateY(FLOOR_Y - 90);
        coilLeft.setTranslateZ(ARENA_CENTER_Z);
        for (int i = 0; i < 3; i++) {
            Cylinder ring = new Cylinder(28, 6);
            ring.setMaterial(new PhongMaterial(Color.web("#22d3ee", 0.8)));
            ring.setTranslateX(-385);
            ring.setTranslateY(FLOOR_Y - 130 + i * 40);
            ring.setTranslateZ(ARENA_CENTER_Z);
            leftCoilRings.getChildren().add(ring);
        }

        rightCoilRings = new Group();
        Cylinder coilRight = new Cylinder(20, 140);
        coilRight.setMaterial(metalMat);
        coilRight.setTranslateX(385);
        coilRight.setTranslateY(FLOOR_Y - 90);
        coilRight.setTranslateZ(ARENA_CENTER_Z);
        for (int i = 0; i < 3; i++) {
            Cylinder ring = new Cylinder(28, 6);
            ring.setMaterial(new PhongMaterial(Color.web("#a855f7", 0.8)));
            ring.setTranslateX(385);
            ring.setTranslateY(FLOOR_Y - 130 + i * 40);
            ring.setTranslateZ(ARENA_CENTER_Z);
            rightCoilRings.getChildren().add(ring);
        }

        turbineBlades = new Group();
        Cylinder turbineHub = new Cylinder(18, 12);
        turbineHub.setMaterial(metalMat);
        turbineHub.setRotationAxis(Rotate.X_AXIS);
        turbineHub.setRotate(90);
        turbineBlades.getChildren().add(turbineHub);

        PhongMaterial bladeMat = new PhongMaterial(Color.web("#38bdf8", 0.75));
        for (int i = 0; i < 6; i++) {
            Box blade = new Box(6, 42, 2);
            blade.setMaterial(bladeMat);
            blade.setRotationAxis(Rotate.Z_AXIS);
            blade.setRotate(i * 60.0);
            turbineBlades.getChildren().add(blade);
        }
        turbineBlades.setTranslateX(0);
        turbineBlades.setTranslateY(FLOOR_Y - 215);
        turbineBlades.setTranslateZ(ARENA_CENTER_Z + 240);

        machineryGroup.getChildren().addAll(coilLeft, leftCoilRings, coilRight, rightCoilRings, turbineBlades);
    }

    private void buildArena() {
        PhongMaterial floorMat = ProceduralTextures.material(ProceduralTextures.Kind.CIRCUIT);
        Box floor = new Box(780, 10, 600);
        floor.setMaterial(floorMat);
        floor.setTranslateX(0);
        floor.setTranslateY(FLOOR_Y + 5);
        floor.setTranslateZ(ARENA_CENTER_Z);
        arenaGroup.getChildren().add(floor);

        PhongMaterial windowFrameMat = ProceduralTextures.material(ProceduralTextures.Kind.BRUSHED_METAL);
        double backZ = ARENA_CENTER_Z + 295;

        Box sill = new Box(780, 22, 16);
        sill.setMaterial(windowFrameMat);
        sill.setTranslateX(0);
        sill.setTranslateY(FLOOR_Y - 20);
        sill.setTranslateZ(backZ);

        Box header = new Box(780, 20, 16);
        header.setMaterial(windowFrameMat);
        header.setTranslateX(0);
        header.setTranslateY(FLOOR_Y - 235);
        header.setTranslateZ(backZ);

        Box postLeft = new Box(16, 220, 16);
        postLeft.setMaterial(windowFrameMat);
        postLeft.setTranslateX(-385);
        postLeft.setTranslateY(FLOOR_Y - 125);
        postLeft.setTranslateZ(backZ);

        Box postRight = new Box(16, 220, 16);
        postRight.setMaterial(windowFrameMat);
        postRight.setTranslateX(385);
        postRight.setTranslateY(FLOOR_Y - 125);
        postRight.setTranslateZ(backZ);

        for (int i = 1; i <= 3; i++) {
            Box mullion = new Box(8, 200, 12);
            mullion.setMaterial(windowFrameMat);
            mullion.setTranslateX(-380 + i * 190);
            mullion.setTranslateY(FLOOR_Y - 125);
            mullion.setTranslateZ(backZ);
            arenaGroup.getChildren().add(mullion);
        }

        Box glass = new Box(760, 195, 3);
        PhongMaterial glassMat = new PhongMaterial(Color.web("#06122c", 0.45));
        glassMat.setSpecularColor(Color.web("#38bdf8", 0.8));
        glassMat.setSpecularPower(40);
        glass.setMaterial(glassMat);
        glass.setTranslateX(0);
        glass.setTranslateY(FLOOR_Y - 125);
        glass.setTranslateZ(backZ + 4);

        arenaGroup.getChildren().addAll(sill, header, postLeft, postRight, glass);

        Box wallLeft = new Box(12, 90, 600);
        wallLeft.setMaterial(windowFrameMat);
        wallLeft.setTranslateX(-390);
        wallLeft.setTranslateY(FLOOR_Y - 45);
        wallLeft.setTranslateZ(ARENA_CENTER_Z);

        Box wallRight = new Box(12, 90, 600);
        wallRight.setMaterial(windowFrameMat);
        wallRight.setTranslateX(390);
        wallRight.setTranslateY(FLOOR_Y - 45);
        wallRight.setTranslateZ(ARENA_CENTER_Z);
        arenaGroup.getChildren().addAll(wallLeft, wallRight);

        PhongMaterial gridMat = new PhongMaterial(Color.web("#22d3ee", 0.45));
        gridMat.setSpecularColor(Color.web("#ffffff", 0.4));
        for (int i = -4; i <= 4; i++) {
            Box lineX = new Box(780, 1.2, 2.2);
            lineX.setMaterial(gridMat);
            lineX.setTranslateX(0);
            lineX.setTranslateY(FLOOR_Y - 0.6);
            lineX.setTranslateZ(ARENA_CENTER_Z + i * (600.0 / 8));

            Box lineZ = new Box(2.2, 1.2, 600);
            lineZ.setMaterial(gridMat);
            lineZ.setTranslateX(i * (780.0 / 8));
            lineZ.setTranslateY(FLOOR_Y - 0.6);
            lineZ.setTranslateZ(ARENA_CENTER_Z);
            arenaGroup.getChildren().addAll(lineX, lineZ);
        }

        buildReactorPlatform();

        PhongMaterial pillarMat = ProceduralTextures.material(ProceduralTextures.Kind.SERVER_LEDS);
        double[][] pillarPositions = {
                {-355, ARENA_CENTER_Z - 260},
                {355, ARENA_CENTER_Z - 260},
                {-355, ARENA_CENTER_Z + 250},
                {355, ARENA_CENTER_Z + 250}
        };
        for (double[] pos : pillarPositions) {
            Cylinder pillar = new Cylinder(12, 170);
            pillar.setMaterial(pillarMat);
            pillar.setTranslateX(pos[0]);
            pillar.setTranslateY(FLOOR_Y - 85);
            pillar.setTranslateZ(pos[1]);

            Sphere cap = new Sphere(15);
            PhongMaterial capMat = new PhongMaterial(Color.web("#22d3ee"));
            capMat.setSpecularColor(Color.WHITE);
            cap.setMaterial(capMat);
            cap.setTranslateX(pos[0]);
            cap.setTranslateY(FLOOR_Y - 175);
            cap.setTranslateZ(pos[1]);
            arenaGroup.getChildren().addAll(pillar, cap);
        }

        PhongMaterial termMat = ProceduralTextures.material(ProceduralTextures.Kind.BRUSHED_METAL);
        for (int i = 0; i < 3; i++) {
            Box terminal = new Box(42, 58, 18);
            terminal.setMaterial(termMat);
            terminal.setTranslateX(-170 + i * 170);
            terminal.setTranslateY(FLOOR_Y - 29);
            terminal.setTranslateZ(ARENA_CENTER_Z + 265);

            Box screen = new Box(32, 26, 2.5);
            PhongMaterial screenMat = new PhongMaterial(Color.web("#22d3ee", 0.92));
            screenMat.setSpecularColor(Color.WHITE);
            screen.setMaterial(screenMat);
            screen.setTranslateX(-170 + i * 170);
            screen.setTranslateY(FLOOR_Y - 45);
            screen.setTranslateZ(ARENA_CENTER_Z + 255);
            arenaGroup.getChildren().addAll(terminal, screen);
        }
    }

    private void buildReactorPlatform() {
        reactorPadMat = new PhongMaterial(Color.web("#1e3a5f"));
        reactorPadMat.setSpecularColor(Color.web("#22d3ee", 0.9));
        reactorPadMat.setSpecularPower(25);

        reactorPad = new Cylinder(52, 5.5);
        reactorPad.setMaterial(reactorPadMat);
        reactorPad.setTranslateX(0);
        reactorPad.setTranslateY(FLOOR_Y - 2.8);
        reactorPad.setTranslateZ(ARENA_CENTER_Z);

        reactorCore = new Box(20, 20, 20);
        PhongMaterial coreMat = new PhongMaterial(Color.web("#34d399", 0.88));
        coreMat.setSpecularColor(Color.WHITE);
        coreMat.setSpecularPower(30);
        reactorCore.setMaterial(coreMat);
        reactorCore.setTranslateX(0);
        reactorCore.setTranslateY(FLOOR_Y - 18);
        reactorCore.setTranslateZ(ARENA_CENTER_Z);

        arenaGroup.getChildren().addAll(reactorPad, reactorCore);
    }

    private void buildLighting() {
        AmbientLight ambient = new AmbientLight(Color.color(0.42, 0.46, 0.62));
        worldRoot.getChildren().add(ambient);

        keyLight = new PointLight(Color.web("#a5c9ff"));
        keyLight.setTranslateX(0);
        keyLight.setTranslateY(-180);
        keyLight.setTranslateZ(-200);
        worldRoot.getChildren().add(keyLight);

        rimLight = new PointLight(Color.web("#c084fc"));
        rimLight.setTranslateX(380);
        rimLight.setTranslateY(-90);
        rimLight.setTranslateZ(320);
        worldRoot.getChildren().add(rimLight);

        fillLight = new PointLight(Color.web("#22d3ee", 0.65));
        fillLight.setTranslateX(-380);
        fillLight.setTranslateY(0);
        fillLight.setTranslateZ(0);
        worldRoot.getChildren().add(fillLight);

        reactorLight = new PointLight(Color.web("#34d399", 0.75));
        reactorLight.setTranslateX(0);
        reactorLight.setTranslateY(FLOOR_Y - 32);
        reactorLight.setTranslateZ(ARENA_CENTER_Z);
        worldRoot.getChildren().add(reactorLight);
    }

    private Group buildPlayer() {
        Group player = new Group();

        PhongMaterial bodyMat = new PhongMaterial(Color.web("#0e7490"));
        bodyMat.setSpecularColor(Color.web("#22d3ee"));
        bodyMat.setSpecularPower(30);
        playerBody = new Box(20, 32, 16);
        playerBody.setMaterial(bodyMat);
        playerBody.setTranslateY(-16);

        PhongMaterial headMat = new PhongMaterial(Color.web("#065f46"));
        headMat.setSpecularColor(Color.web("#34d399"));
        headMat.setSpecularPower(25);
        playerHead = new Sphere(11);
        playerHead.setMaterial(headMat);
        playerHead.setTranslateY(-38);

        playerLight = new PointLight(Color.web("#22d3ee", 0.75));
        playerLight.setTranslateY(-24);

        PhongMaterial visorMat = new PhongMaterial(Color.web("#fbbf24"));
        visorMat.setSpecularColor(Color.WHITE);
        visorMat.setSpecularPower(40);
        playerVisor = new Box(15, 6, 3.5);
        playerVisor.setMaterial(visorMat);
        playerVisor.setTranslateY(-39);
        playerVisor.setTranslateZ(10.5);

        PhongMaterial armMat = new PhongMaterial(Color.web("#1e3a5f"));
        armMat.setSpecularColor(Color.web("#3b82f6"));
        Box leftArm = new Box(6, 26, 6);
        leftArm.setMaterial(armMat);
        leftArm.setTranslateX(-15);
        leftArm.setTranslateY(-14);

        rightArm = new Box(6, 26, 6);
        rightArm.setMaterial(armMat);
        rightArm.setTranslateX(15);
        rightArm.setTranslateY(-14);

        scannerDevice = buildNetLauncher();

        PhongMaterial legMat = new PhongMaterial(Color.web("#0f172a"));
        legMat.setSpecularColor(Color.web("#64748b"));
        Box leftLeg = new Box(7, 18, 7);
        leftLeg.setMaterial(legMat);
        leftLeg.setTranslateX(-6);
        leftLeg.setTranslateY(8);

        Box rightLeg = new Box(7, 18, 7);
        rightLeg.setMaterial(legMat);
        rightLeg.setTranslateX(6);
        rightLeg.setTranslateY(8);

        PhongMaterial packMat = ProceduralTextures.material(ProceduralTextures.Kind.SERVER_LEDS);
        packMat.setSpecularColor(Color.web("#38bdf8"));
        Box backPack = new Box(14, 20, 7);
        backPack.setMaterial(packMat);
        backPack.setTranslateY(-17);
        backPack.setTranslateZ(-10);

        player.getChildren().addAll(playerBody, playerHead, playerLight, playerVisor, leftArm, rightArm,
                leftLeg, rightLeg, backPack);

        player.setTranslateX(0);
        player.setTranslateY(FLOOR_Y);
        player.setTranslateZ(ARENA_CENTER_Z);
        return player;
    }

    private Group buildNetLauncher() {
        Group launcher = new Group();
        PhongMaterial casing = new PhongMaterial(Color.web("#0f274b"));
        casing.setSpecularColor(Color.web("#38bdf8"));
        casing.setSpecularPower(45);
        PhongMaterial trim = new PhongMaterial(Color.web("#22d3ee"));
        trim.setSpecularColor(Color.WHITE);
        PhongMaterial gripMaterial = new PhongMaterial(Color.web("#334155"));
        gripMaterial.setSpecularColor(Color.web("#94a3b8"));

        Sphere glove = new Sphere(6);
        glove.setMaterial(gripMaterial);
        glove.setTranslateZ(-3);
        Box receiver = new Box(11, 9, 22);
        receiver.setMaterial(casing);
        receiver.setTranslateZ(8);
        Box topRail = new Box(5, 2, 20);
        topRail.setMaterial(trim);
        topRail.setTranslateY(-5);
        topRail.setTranslateZ(8);
        Box grip = new Box(7, 12, 8);
        grip.setMaterial(gripMaterial);
        grip.setTranslateY(9);
        grip.setTranslateZ(3);

        Cylinder barrel = new Cylinder(3.2, 22);
        barrel.setMaterial(trim);
        barrel.setRotationAxis(Rotate.X_AXIS);
        barrel.setRotate(90);
        barrel.setTranslateY(-1);
        barrel.setTranslateZ(27);
        Cylinder muzzle = new Cylinder(5.5, 3);
        muzzle.setMaterial(new PhongMaterial(Color.web("#67e8f9")));
        muzzle.setRotationAxis(Rotate.X_AXIS);
        muzzle.setRotate(90);
        muzzle.setTranslateZ(39);
        Box battery = new Box(5, 5, 12);
        battery.setMaterial(ProceduralTextures.material(ProceduralTextures.Kind.SERVER_LEDS));
        battery.setTranslateX(7);
        battery.setTranslateY(1);
        battery.setTranslateZ(9);

        muzzleFlash = new Sphere(7);
        muzzleFlash.setMaterial(new PhongMaterial(Color.web("#fbbf24", 0.9)));
        muzzleFlash.setTranslateZ(45);
        muzzleFlash.setVisible(false);
        muzzleLight = new PointLight(Color.web("#fbbf24", 0.95));
        muzzleLight.setTranslateZ(43);
        muzzleLight.setVisible(false);
        launcher.getChildren().addAll(glove, receiver, topRail, grip, barrel, muzzle,
            battery, muzzleFlash, muzzleLight);
        launcher.setTranslateX(15);
        launcher.setTranslateY(-26);
        launcher.setTranslateZ(9);
        return launcher;
    }

    private Group buildNetMesh() {
        Group net = new Group();
        PhongMaterial netMat = new PhongMaterial(Color.web("#34d399", 0.8));
        netMat.setSpecularColor(Color.WHITE);
        netMat.setSpecularPower(30);

        netBeam = new Box(5.5, 5.5, 90);
        netBeam.setMaterial(netMat);
        netBeam.setTranslateY(-20);

        PhongMaterial tipMat = new PhongMaterial(Color.web("#fbbf24", 0.95));
        tipMat.setSpecularColor(Color.WHITE);
        tipMat.setSpecularPower(45);
        netTip = new Box(38, 26, 9);
        netTip.setMaterial(tipMat);
        netTip.setTranslateY(-20);
        netTip.setTranslateZ(50);

        PhongMaterial frameMat = new PhongMaterial(Color.web("#22d3ee", 0.65));
        Box leftFrame = new Box(3, 22, 85);
        leftFrame.setMaterial(frameMat);
        leftFrame.setTranslateX(-18);
        leftFrame.setTranslateY(-20);

        Box rightFrame = new Box(3, 22, 85);
        rightFrame.setMaterial(frameMat);
        rightFrame.setTranslateX(18);
        rightFrame.setTranslateY(-20);

        net.getChildren().addAll(netBeam, netTip, leftFrame, rightFrame);
        net.setTranslateX(0);
        net.setTranslateY(FLOOR_Y);
        net.setTranslateZ(ARENA_CENTER_Z);
        return net;
    }

    private void buildScannerBeam() {
        scanBeam = new Cylinder(2.0, 100);
        PhongMaterial beamMat = new PhongMaterial(Color.web("#22d3ee", 0.70));
        beamMat.setSpecularColor(Color.WHITE);
        scanBeam.setMaterial(beamMat);
        scanBeam.setVisible(false);

        scanPulseRing = new Torus(8, 2);
        scanPulseRing.setVisible(false);

        targetReticle = new Group();
        PhongMaterial reticleMat = new PhongMaterial(Color.web("#22d3ee", 0.85));
        reticleMat.setSpecularColor(Color.WHITE);
        for (int i = 0; i < 4; i++) {
            Box corner = new Box(8, 8, 1);
            corner.setMaterial(reticleMat);
            double rx = (i % 2 == 0 ? -1 : 1) * 18;
            double ry = (i < 2 ? -1 : 1) * 18;
            corner.setTranslateX(rx);
            corner.setTranslateY(ry);
            targetReticle.getChildren().add(corner);
        }
        targetReticle.setVisible(false);

        scannerGroup.getChildren().addAll(scanBeam, scanPulseRing.group, targetReticle);
    }

    private void buildAmbientMotes() {
        PhongMaterial moteMatCyan = new PhongMaterial(Color.web("#22d3ee", 0.85));
        moteMatCyan.setSpecularColor(Color.WHITE);
        PhongMaterial moteMatAmber = new PhongMaterial(Color.web("#fbbf24", 0.85));
        moteMatAmber.setSpecularColor(Color.WHITE);

        for (int i = 0; i < AMBIENT_MOTES_COUNT; i++) {
            double x = (random.nextDouble() - 0.5) * 640;
            double y = FLOOR_Y - 10 - random.nextDouble() * 180;
            double z = ARENA_CENTER_Z + (random.nextDouble() - 0.5) * 440;
            Box box = new Box(3.0, 3.0, 3.0);
            box.setMaterial(i % 3 == 0 ? moteMatAmber : moteMatCyan);
            box.setTranslateX(x);
            box.setTranslateY(y);
            box.setTranslateZ(z);
            motesGroup.getChildren().add(box);
            ambientMotes.add(new AmbientMote(box, 15 + random.nextDouble() * 25, x, z));
        }
    }

    private void updateCamera(double dt) {
        double yaw = Math.toRadians(playerFacingVisual);
        double targetX = playerX;
        double targetY;
        double targetZ = ARENA_CENTER_Z + playerZ;
        if (cameraMode == CameraMode.TPP) {
            targetX -= Math.sin(yaw) * tppDistance;
            targetZ -= Math.cos(yaw) * tppDistance;
            targetY = FLOOR_Y - tppCameraHeight - jumpHeight;
            targetX = Math.max(-350.0, Math.min(350.0, targetX));
            targetZ = Math.max(ARENA_CENTER_Z - 265.0,
                Math.min(ARENA_CENTER_Z + 265.0, targetZ));
            playerModel.setOpacity(Math.min(1.0, playerModel.getOpacity() + 0.08));
            playerModel.setVisible(true);
        } else {
            targetY = FLOOR_Y - fppCameraHeight - jumpHeight;
            double opacity = Math.max(0.0, playerModel.getOpacity() - 0.12);
            playerModel.setOpacity(opacity);
            playerModel.setVisible(opacity > 0.01);
        }
        double smoothing = 1.0 - Math.exp(-cameraSmoothing * dt);
        cameraCurrentX += (targetX - cameraCurrentX) * smoothing;
        cameraCurrentY += (targetY - cameraCurrentY) * smoothing;
        cameraCurrentZ += (targetZ - cameraCurrentZ) * smoothing;
        cameraCurrentPitch += (cameraPitchDegrees - cameraCurrentPitch) * smoothing;
        camera.setTranslateX(cameraCurrentX);
        camera.setTranslateY(cameraCurrentY);
        camera.setTranslateZ(cameraCurrentZ);
        cameraYaw.setAngle(playerFacingVisual);
        cameraPitch.setAngle(cameraCurrentPitch);
    }

    private void updateWeapon(double dt) {
        weaponWorldGroup.setTranslateX(playerX);
        weaponWorldGroup.setTranslateY(FLOOR_Y - jumpHeight);
        weaponWorldGroup.setTranslateZ(ARENA_CENTER_Z + playerZ);
        weaponYaw.setAngle(playerFacingVisual);
        weaponPitch.setAngle(cameraPitchDegrees);

        shootingTimer = Math.max(0.0, shootingTimer - dt);
        double shotProgress = shootingTimer / 0.24;
        rightArm.setRotationAxis(Rotate.X_AXIS);
        rightArm.setRotate(-28.0 * shotProgress);
        scannerDevice.setTranslateZ(9.0 - 8.0 * shotProgress);
        muzzleFlash.setVisible(shootingTimer > 0);
        muzzleLight.setVisible(shootingTimer > 0);
        double flashScale = 0.65 + 0.6 * Math.sin((1.0 - shotProgress) * Math.PI);
        muzzleFlash.setScaleX(flashScale);
        muzzleFlash.setScaleY(flashScale);
        muzzleFlash.setScaleZ(flashScale);
    }

    private static boolean isInsideNode(Node node, Node ancestor) {
        while (node != null) {
            if (node == ancestor) {
                return true;
            }
            node = node.getParent();
        }
        return false;
    }

    private void updatePlayer(double dt, double facingDegrees) {
        playerFacing = facingDegrees;
        double diff = playerFacing - playerFacingVisual;
        while (diff > 180) diff -= 360;
        while (diff < -180) diff += 360;
        playerFacingVisual += diff * Math.min(1.0, dt * 11);

        if (jumpHeight > 0 || jumpVelocity > 0) {
            jumpVelocity -= 1100 * dt;
            jumpHeight = Math.max(0, jumpHeight + jumpVelocity * dt);
            if (jumpHeight == 0) {
                jumpVelocity = 0;
            }
        }

        playerModel.setRotationAxis(Rotate.Y_AXIS);
        playerModel.setRotate(playerFacingVisual);
        playerModel.setTranslateY(FLOOR_Y - jumpHeight);

        playerIdleTime += dt * 3.0;
        double breath = Math.sin(playerIdleTime);
        playerBody.setTranslateY(-16 + breath * 1.2);
        playerHead.setTranslateY(-38 + breath * 0.8);
        playerVisor.setTranslateY(-39 + breath * 0.8);

        if (Math.abs(playerRecoilZ) > 0.05) {
            playerRecoilZ *= Math.max(0.0, 1.0 - dt * 8.0);
        } else {
            playerRecoilZ = 0;
        }
        double angleRad = Math.toRadians(playerFacingVisual);
        playerModel.setTranslateX(playerX - Math.sin(angleRad) * playerRecoilZ);
        playerModel.setTranslateZ(ARENA_CENTER_Z + playerZ - Math.cos(angleRad) * playerRecoilZ);

        if (playerSquash > 1.01) {
            playerSquash += (1.0 - playerSquash) * Math.min(1.0, dt * 9.0);
            playerModel.setScaleX(playerSquash);
            playerModel.setScaleY(2.0 - playerSquash);
            playerModel.setScaleZ(playerSquash);
        } else {
            playerModel.setScaleX(1.0);
            playerModel.setScaleY(1.0);
            playerModel.setScaleZ(1.0);
        }
    }

    private void updateNet(BugHunterGame.NetState net, double dt) {
        boolean shouldShow = net.active() || net.phase() == BugHunterGame.NetState.Phase.RETRACT;
        if (shouldShow && !netVisible) {
            netMesh.setVisible(true);
            netVisible = true;
            netAnimTime = 0;
        } else if (!shouldShow && netVisible) {
            netMesh.setVisible(false);
            netVisible = false;
        }
        if (netVisible) {
            netAnimTime += dt;
            double reach = net.reach() * ARENA_SCALE * 0.35;
            netBeam.setDepth(reach);
            netBeam.setTranslateZ(reach / 2 + 12);
            netTip.setTranslateZ(reach + 16);

            double pulse = 0.95 + 0.18 * Math.sin(netAnimTime * 22);
            netTip.setScaleX(pulse);
            netTip.setScaleY(pulse);
        }
        netGroup.setTranslateX(playerX);
        netGroup.setTranslateY(cameraMode == CameraMode.FPP
            ? FLOOR_Y - fppCameraHeight + 22.0 - jumpHeight
            : FLOOR_Y - jumpHeight);
        netGroup.setTranslateZ(ARENA_CENTER_Z + playerZ);
        netGroup.setRotationAxis(Rotate.Y_AXIS);
        netGroup.setRotate(playerFacingVisual);
    }

    private void updateReactorVisuals(double dt) {
        reactorPulse += dt * 4.0;
        if (reactorActive) {
            reactorCore.setRotate(reactorPulse * 35.0);
            double glow = 0.6 + 0.35 * Math.sin(reactorPulse * 3);
            reactorLight.setColor(Color.web("#34d399", glow));
            if (random.nextDouble() < 0.3) {
                particles.burst((random.nextDouble() - 0.5) * 40, FLOOR_Y - 10,
                        ARENA_CENTER_Z + (random.nextDouble() - 0.5) * 40, Color.web("#34d399"), 2);
            }
        } else {
            reactorLight.setColor(Color.web("#1e3a5f", 0.3));
        }
    }

    private void updateMachinery(double dt) {
        if (turbineBlades != null) {
            turbineBlades.setRotate(turbineBlades.getRotate() + dt * 140.0);
        }
        if (leftCoilRings != null) {
            leftCoilRings.setRotate(leftCoilRings.getRotate() + dt * 65.0);
        }
        if (rightCoilRings != null) {
            rightCoilRings.setRotate(rightCoilRings.getRotate() - dt * 65.0);
        }
    }

    private void updateScannerBeam(double dt) {
        BugModel targetModel = (currentTargetKey != null) ? bugModels.get(currentTargetKey) : null;
        if (targetModel == null && !bugModels.isEmpty()) {
            BugModel nearest = null;
            double nearestDist = Double.MAX_VALUE;
            for (BugModel m : bugModels.values()) {
                double d = Math.hypot(m.group.getTranslateX() - playerX,
                    m.group.getTranslateZ() - ARENA_CENTER_Z - playerZ);
                if (d < nearestDist) {
                    nearestDist = d;
                    nearest = m;
                }
            }
            targetModel = nearest;
        }

        if (targetModel != null) {
            double startX = playerModel.getTranslateX();
            double startY = FLOOR_Y - 26;
            double startZ = playerModel.getTranslateZ();

            double endX = targetModel.group.getTranslateX();
            double endY = targetModel.group.getTranslateY();
            double endZ = targetModel.group.getTranslateZ();

            double dx = endX - startX;
            double dy = endY - startY;
            double dz = endZ - startZ;
            double distance = Math.sqrt(dx * dx + dy * dy + dz * dz);

            if (distance > 0.01) {
                scanBeam.setVisible(true);
                scanBeam.setHeight(distance);
                scanBeam.setTranslateX((startX + endX) / 2);
                scanBeam.setTranslateY((startY + endY) / 2);
                scanBeam.setTranslateZ((startZ + endZ) / 2);

                Point3D up = new Point3D(0, 1, 0);
                Point3D dir = new Point3D(dx, dy, dz).normalize();
                Point3D axis = up.crossProduct(dir);
                double angle = Math.acos(Math.max(-1.0, Math.min(1.0, up.dotProduct(dir))));
                if (axis.magnitude() > 0.001) {
                    scanBeam.setRotationAxis(axis);
                    scanBeam.setRotate(Math.toDegrees(angle));
                }

                scanPulseProgress = (scanPulseProgress + dt * 1.8) % 1.0;
                double pulseX = startX + dx * scanPulseProgress;
                double pulseY = startY + dy * scanPulseProgress;
                double pulseZ = startZ + dz * scanPulseProgress;
                scanPulseRing.setVisible(true);
                scanPulseRing.setPosition(pulseX, pulseY, pulseZ);

                targetReticle.setVisible(true);
                targetReticle.setTranslateX(endX);
                targetReticle.setTranslateY(endY);
                targetReticle.setTranslateZ(endZ);
                targetReticle.setRotate(targetReticle.getRotate() + dt * 90.0);
            }
        } else {
            scanBeam.setVisible(false);
            scanPulseRing.setVisible(false);
            targetReticle.setVisible(false);
        }
    }

    private void updateFragments(double dt) {
        for (CodeFragment3D fragment : activeFragments) {
            fragment.update(dt);
        }
    }

    private void updateAmbientMotes(double dt) {
        for (AmbientMote mote : ambientMotes) {
            mote.update(dt);
        }
    }

    private void updateGlitchLighting(double dt) {
        if (glitchTimer > 0) {
            glitchTimer -= dt;
            keyLight.setColor(Color.web("#ff2244"));
            fillLight.setColor(Color.web("#ff4466", 0.8));
        } else {
            keyLight.setColor(Color.web("#a5c9ff"));
            fillLight.setColor(Color.web("#22d3ee", 0.65));
        }
    }

    private void animateBugModels(double dt) {
        for (BugModel model : bugModels.values()) {
            double ease = Math.min(1.0, dt * 7.5);
            double cx = model.group.getTranslateX();
            double cz = model.group.getTranslateZ();
            model.group.setTranslateX(cx + (model.targetX - cx) * ease);
            model.group.setTranslateZ(cz + (model.targetZ - cz) * ease);

            model.bobPhase += dt * model.bobSpeed;
            double bob = Math.sin(model.bobPhase) * 5.0;
            model.group.setTranslateY(FLOOR_Y - model.floatHeight + bob);

            model.spinAngle += dt * model.spinSpeed;
            model.coreNode.setRotationAxis(Rotate.Y_AXIS);
            model.coreNode.setRotate(model.spinAngle);

            if (model.leftWing != null && model.rightWing != null) {
                double wingFlutter = Math.sin(model.bobPhase * 9.0) * 35.0;
                model.leftWing.setRotate(25.0 + wingFlutter);
                model.rightWing.setRotate(-25.0 - wingFlutter);
            }

            if (model.shieldAssembly != null) {
                model.shieldAssembly.setRotate(-model.spinAngle * 1.5);
            }

            if (model.flashTimer > 0) {
                model.flashTimer -= dt;
                if (model.primaryMaterial != null) {
                    model.primaryMaterial.setDiffuseColor(Color.WHITE);
                    model.primaryMaterial.setSpecularColor(Color.WHITE);
                }
            } else if (model.primaryMaterial != null && model.originalColor != null) {
                model.primaryMaterial.setDiffuseColor(model.originalColor);
                model.primaryMaterial.setSpecularColor(Color.WHITE);
            }
        }
    }

    static final class BugModel {
        final Group group;
        final Group coreNode;
        final String type;
        Runnable onSelect;
        double targetX;
        double targetZ;
        double bobPhase;
        double bobSpeed;
        double floatHeight;
        double spinAngle;
        double spinSpeed;
        double flashTimer;
        Box leftWing;
        Box rightWing;
        Group shieldAssembly;
        PhongMaterial primaryMaterial;
        Color originalColor;

        BugModel(String type, double x, double z) {
            this.type = type;
            this.targetX = x * ARENA_SCALE;
            this.targetZ = ARENA_CENTER_Z + z * ARENA_SCALE;
            group = new Group();
            coreNode = new Group();
            bobPhase = Math.random() * Math.PI * 2;

            switch (type) {
                case "elite" -> buildElite();
                case "armored" -> buildArmored();
                case "hopper" -> buildHopper();
                case "speed" -> buildSpeed();
                default -> buildBasic();
            }

            group.getChildren().add(coreNode);
            group.setTranslateX(targetX);
            group.setTranslateZ(targetZ);
            group.setTranslateY(FLOOR_Y - floatHeight);
        }

        private void buildBasic() {
            floatHeight = 50;
            bobSpeed = 3.2;
            spinSpeed = 40;
            originalColor = Color.WHITE;
            primaryMaterial = ProceduralTextures.material(ProceduralTextures.Kind.BUG_CARAPACE);
            primaryMaterial.setSpecularColor(Color.WHITE);
            primaryMaterial.setSpecularPower(25);
            Sphere core = new Sphere(12);
            core.setMaterial(primaryMaterial);

            PhongMaterial wingMat = new PhongMaterial(Color.web("#38bdf8", 0.7));
            wingMat.setSpecularColor(Color.WHITE);
            leftWing = new Box(16, 2.5, 9);
            leftWing.setMaterial(wingMat);
            leftWing.setTranslateX(-13);
            leftWing.setTranslateY(-2);
            leftWing.setRotationAxis(Rotate.Z_AXIS);
            leftWing.setRotate(25);

            rightWing = new Box(16, 2.5, 9);
            rightWing.setMaterial(wingMat);
            rightWing.setTranslateX(13);
            rightWing.setTranslateY(-2);
            rightWing.setRotationAxis(Rotate.Z_AXIS);
            rightWing.setRotate(-25);

            PhongMaterial eyeMat = new PhongMaterial(Color.web("#ff4d5e"));
            eyeMat.setSpecularColor(Color.WHITE);
            Sphere leftEye = new Sphere(3.5);
            leftEye.setMaterial(eyeMat);
            leftEye.setTranslateX(-5);
            leftEye.setTranslateY(-4);
            leftEye.setTranslateZ(-10);

            Sphere rightEye = new Sphere(3.5);
            rightEye.setMaterial(eyeMat);
            rightEye.setTranslateX(5);
            rightEye.setTranslateY(-4);
            rightEye.setTranslateZ(-10);

            coreNode.getChildren().addAll(core, leftWing, rightWing, leftEye, rightEye);
        }

        private void buildSpeed() {
            floatHeight = 52;
            bobSpeed = 5.5;
            spinSpeed = 95;
            originalColor = Color.web("#fbbf24");
            primaryMaterial = new PhongMaterial(originalColor);
            primaryMaterial.setSpecularColor(Color.WHITE);
            primaryMaterial.setSpecularPower(30);
            Box body = new Box(10, 10, 22);
            body.setMaterial(primaryMaterial);

            PhongMaterial trailMat = new PhongMaterial(Color.web("#f59e0b", 0.5));
            Box trail1 = new Box(4.5, 4.5, 13);
            trail1.setMaterial(trailMat);
            trail1.setTranslateZ(18);

            Box trail2 = new Box(2.8, 2.8, 10);
            trail2.setMaterial(trailMat);
            trail2.setTranslateZ(26);

            PhongMaterial eyeMat = new PhongMaterial(Color.web("#ef4444"));
            Sphere eye = new Sphere(3.8);
            eye.setMaterial(eyeMat);
            eye.setTranslateZ(-12);

            coreNode.getChildren().addAll(body, trail1, trail2, eye);
        }

        private void buildHopper() {
            floatHeight = 56;
            bobSpeed = 6.2;
            spinSpeed = 55;
            originalColor = Color.web("#a855f7");
            primaryMaterial = new PhongMaterial(originalColor);
            primaryMaterial.setSpecularColor(Color.WHITE);
            primaryMaterial.setSpecularPower(25);
            Sphere core = new Sphere(13);
            core.setMaterial(primaryMaterial);

            PhongMaterial legMat = new PhongMaterial(Color.web("#7c3aed"));
            for (int i = 0; i < 4; i++) {
                double angle = Math.toRadians(i * 90 + 45);
                Cylinder leg = new Cylinder(2.5, 20);
                leg.setMaterial(legMat);
                leg.setTranslateX(Math.cos(angle) * 12);
                leg.setTranslateZ(Math.sin(angle) * 12);
                leg.setTranslateY(9);
                leg.setRotationAxis(new Point3D(Math.sin(angle), 0, -Math.cos(angle)));
                leg.setRotate(30);
                coreNode.getChildren().add(leg);
            }

            PhongMaterial eyeMat = new PhongMaterial(Color.web("#fbbf24"));
            Sphere eye = new Sphere(4.8);
            eye.setMaterial(eyeMat);
            eye.setTranslateY(-11);
            coreNode.getChildren().addAll(core, eye);
        }

        private void buildArmored() {
            floatHeight = 48;
            bobSpeed = 2.2;
            spinSpeed = 28;
            originalColor = Color.web("#dc2626");
            primaryMaterial = new PhongMaterial(originalColor);
            primaryMaterial.setSpecularColor(Color.WHITE);

            PhongMaterial shellMat = ProceduralTextures.material(ProceduralTextures.Kind.BRUSHED_METAL);
            Box shell = new Box(24, 20, 24);
            shell.setMaterial(shellMat);

            Sphere inner = new Sphere(9);
            inner.setMaterial(primaryMaterial);
            inner.setTranslateY(-2);

            PhongMaterial plateMat = new PhongMaterial(Color.web("#334155"));
            plateMat.setSpecularColor(Color.web("#f1f5f9", 0.9));
            plateMat.setSpecularPower(35);
            Box topPlate = new Box(26, 4, 26);
            topPlate.setMaterial(plateMat);
            topPlate.setTranslateY(-11);

            Box bottomPlate = new Box(26, 4, 26);
            bottomPlate.setMaterial(plateMat);
            bottomPlate.setTranslateY(11);

            coreNode.getChildren().addAll(shell, inner, topPlate, bottomPlate);
        }

        private void buildElite() {
            floatHeight = 60;
            bobSpeed = 2.8;
            spinSpeed = 50;
            originalColor = Color.web("#ef4444");
            primaryMaterial = new PhongMaterial(originalColor);
            primaryMaterial.setSpecularColor(Color.WHITE);
            primaryMaterial.setSpecularPower(30);
            Sphere core = new Sphere(15);
            core.setMaterial(primaryMaterial);

            shieldAssembly = new Group();
            PhongMaterial shieldMat = ProceduralTextures.material(ProceduralTextures.Kind.HEX_SHIELD);
            Box shieldN = new Box(32, 32, 2.5);
            shieldN.setMaterial(shieldMat);
            shieldN.setTranslateZ(-18);

            Box shieldS = new Box(32, 32, 2.5);
            shieldS.setMaterial(shieldMat);
            shieldS.setTranslateZ(18);

            Box shieldE = new Box(2.5, 32, 32);
            shieldE.setMaterial(shieldMat);
            shieldE.setTranslateX(18);

            Box shieldW = new Box(2.5, 32, 32);
            shieldW.setMaterial(shieldMat);
            shieldW.setTranslateX(-18);
            shieldAssembly.getChildren().addAll(shieldN, shieldS, shieldE, shieldW);

            PhongMaterial eyeMat = new PhongMaterial(Color.web("#fbbf24"));
            eyeMat.setSpecularColor(Color.WHITE);
            Sphere leftEye = new Sphere(5);
            leftEye.setMaterial(eyeMat);
            leftEye.setTranslateX(-8);
            leftEye.setTranslateY(-6);
            leftEye.setTranslateZ(-14);

            Sphere rightEye = new Sphere(5);
            rightEye.setMaterial(eyeMat);
            rightEye.setTranslateX(8);
            rightEye.setTranslateY(-6);
            rightEye.setTranslateZ(-14);

            PhongMaterial crownMat = new PhongMaterial(Color.web("#fbbf24", 0.95));
            crownMat.setSpecularColor(Color.WHITE);
            crownMat.setSpecularPower(35);
            for (int i = 0; i < 5; i++) {
                double angle = Math.toRadians(i * 72);
                Box spike = new Box(4, 14, 4);
                spike.setMaterial(crownMat);
                spike.setTranslateX(Math.cos(angle) * 10);
                spike.setTranslateY(-22);
                spike.setTranslateZ(Math.sin(angle) * 10);
                coreNode.getChildren().add(spike);
            }

            coreNode.getChildren().addAll(core, shieldAssembly, leftEye, rightEye);
        }
    }

    static final class CodeFragment3D {
        final Group group = new Group();
        private final Box crystal1;
        private final Box crystal2;
        private final Cylinder orbitalRing;
        private double bobPhase;
        private final double baseY;

        CodeFragment3D(double x, double y, double z, String label) {
            this.baseY = y;
            this.bobPhase = Math.random() * Math.PI * 2;

            PhongMaterial goldMat = new PhongMaterial(Color.web("#fbbf24", 0.9));
            goldMat.setSpecularColor(Color.WHITE);
            goldMat.setSpecularPower(40);

            crystal1 = new Box(14, 14, 14);
            crystal1.setMaterial(goldMat);
            crystal1.setRotationAxis(new Point3D(1, 1, 0));
            crystal1.setRotate(45);

            crystal2 = new Box(10, 10, 10);
            crystal2.setMaterial(new PhongMaterial(Color.web("#38bdf8", 0.75)));
            crystal2.setRotationAxis(new Point3D(0, 1, 1));
            crystal2.setRotate(45);

            orbitalRing = new Cylinder(18, 1.8);
            orbitalRing.setMaterial(new PhongMaterial(Color.web("#34d399", 0.8)));

            group.getChildren().addAll(crystal1, crystal2, orbitalRing);
            group.setTranslateX(x);
            group.setTranslateY(y);
            group.setTranslateZ(z);
        }

        void update(double dt) {
            bobPhase += dt * 3.5;
            group.setTranslateY(baseY + Math.sin(bobPhase) * 6.0);
            group.setRotate(group.getRotate() + dt * 60.0);
            orbitalRing.setRotate(orbitalRing.getRotate() + dt * 90.0);
        }
    }

    private static final class Torus {
        final Group group = new Group();

        Torus(double radius, double thickness) {
            PhongMaterial mat = new PhongMaterial(Color.web("#22d3ee", 0.8));
            mat.setSpecularColor(Color.WHITE);
            int segments = 8;
            for (int i = 0; i < segments; i++) {
                double angle = Math.toRadians(i * (360.0 / segments));
                Box seg = new Box(thickness, thickness, radius * 0.8);
                seg.setMaterial(mat);
                seg.setTranslateX(Math.cos(angle) * radius);
                seg.setTranslateZ(Math.sin(angle) * radius);
                seg.setRotationAxis(Rotate.Y_AXIS);
                seg.setRotate(-Math.toDegrees(angle));
                group.getChildren().add(seg);
            }
        }

        void setPosition(double x, double y, double z) {
            group.setTranslateX(x);
            group.setTranslateY(y);
            group.setTranslateZ(z);
        }

        void setVisible(boolean visible) {
            group.setVisible(visible);
        }
    }

    private static final class AmbientMote {
        final Box box;
        final double speed;
        final double x;
        final double z;

        AmbientMote(Box box, double speed, double x, double z) {
            this.box = box;
            this.speed = speed;
            this.x = x;
            this.z = z;
        }

        void update(double dt) {
            double currentY = box.getTranslateY() - speed * dt;
            if (currentY < FLOOR_Y - 210) {
                currentY = FLOOR_Y - 5;
            }
            box.setTranslateY(currentY);
            box.setRotate(box.getRotate() + dt * 45);
        }
    }

    private static final class ParticlePool {
        private final Random random;
        private final Deque<Box> idle = new ArrayDeque<>();
        private final List<Particle> active = new ArrayList<>();
        private static final double GRAVITY = 190;

        ParticlePool(Group parent, int capacity, Random random) {
            this.random = random;
            for (int i = 0; i < capacity; i++) {
                Box piece = new Box(3.5, 3.5, 3.5);
                piece.setVisible(false);
                parent.getChildren().add(piece);
                idle.add(piece);
            }
        }

        void burst(double x, double y, double z, Color color, int count) {
            PhongMaterial material = new PhongMaterial(color);
            material.setSpecularColor(Color.WHITE);
            for (int i = 0; i < count && !idle.isEmpty(); i++) {
                Box piece = idle.poll();
                piece.setMaterial(material);
                piece.setTranslateX(x);
                piece.setTranslateY(y);
                piece.setTranslateZ(z);
                piece.setScaleX(1);
                piece.setScaleY(1);
                piece.setScaleZ(1);
                piece.setVisible(true);
                active.add(new Particle(piece, 0.45 + random.nextDouble() * 0.4,
                        (random.nextDouble() - 0.5) * 320,
                        -(50 + random.nextDouble() * 210),
                        (random.nextDouble() - 0.5) * 320));
            }
        }

        void update(double dt) {
            Iterator<Particle> iterator = active.iterator();
            while (iterator.hasNext()) {
                Particle p = iterator.next();
                p.remaining -= dt;
                if (p.remaining <= 0) {
                    p.piece.setVisible(false);
                    idle.add(p.piece);
                    iterator.remove();
                    continue;
                }
                p.vy += GRAVITY * dt;
                p.piece.setTranslateX(p.piece.getTranslateX() + p.vx * dt);
                p.piece.setTranslateY(p.piece.getTranslateY() + p.vy * dt);
                p.piece.setTranslateZ(p.piece.getTranslateZ() + p.vz * dt);
                double scale = Math.max(0.05, p.remaining / p.life);
                p.piece.setScaleX(scale);
                p.piece.setScaleY(scale);
                p.piece.setScaleZ(scale);
            }
        }
    }

    private static final class Particle {
        final Box piece;
        final double life;
        final double vx;
        double vy;
        final double vz;
        double remaining;

        Particle(Box piece, double life, double vx, double vy, double vz) {
            this.piece = piece;
            this.life = life;
            this.remaining = life;
            this.vx = vx;
            this.vy = vy;
            this.vz = vz;
        }
    }
}

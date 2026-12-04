import javafx.scene.AmbientLight;
import javafx.scene.Group;
import javafx.scene.Node;
import javafx.scene.PerspectiveCamera;
import javafx.scene.PointLight;
import javafx.scene.SceneAntialiasing;
import javafx.scene.SubScene;
import javafx.scene.layout.StackPane;
import javafx.scene.paint.Color;
import javafx.scene.paint.PhongMaterial;
import javafx.scene.shape.Box;
import javafx.scene.shape.Rectangle;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.Iterator;
import java.util.List;
import java.util.Random;

/**
 * Shared 3D rig for every arcade screen. It owns one SubScene with a perspective camera, the
 * lights, the particle pool, and the camera shake. It has no timer of its own: the app's game
 * loop calls {@link #update(double)}, so stopping the loop stops all 3D motion.
 *
 * <p>A SubScene can be in only one parent, so each framed viewport needs its own instance.</p>
 */
final class Arcade3DScene {
    static final double CAMERA_Z = -1050;
    static final double CAMERA_Y = -85;
    static final double FIELD_OF_VIEW = 55;

    private static final double GRAVITY = 260;
    private static final double FOCUS_EASE = 4.0;

    private final Group world;
    private final PerspectiveCamera camera;
    private final SubScene subScene;
    private final ParticlePool particles;
    private final Random random = new Random(1337);
    private double focusX;
    private double focusY;
    private double cameraX;
    private double cameraY;
    private double shakeStrength;
    private double shakeTotal;
    private double shakeLeft;
    private boolean effectsEnabled = true;

    Arcade3DScene(Group world, double width, double height, Color fill) {
        this.world = world;
        this.camera = createArcadeCamera();
        this.subScene = new SubScene(world, width, height, true, SceneAntialiasing.BALANCED);
        this.subScene.setFill(fill);
        this.subScene.setCamera(camera);
        this.particles = new ParticlePool(world, 120, random);
    }

    /** Builds the arcade world: the neon city grid, floor, and two ambient color lights. */
    static Group buildArcadeWorld() {
        Group worldRoot = new Group();
        AmbientLight ambient = new AmbientLight(Color.color(0.42, 0.48, 0.66));
        PointLight blueLight = new PointLight(Color.web("#3b82f6"));
        blueLight.setTranslateX(-340);
        blueLight.setTranslateY(-170);
        blueLight.setTranslateZ(-100);
        PointLight purpleLight = new PointLight(Color.web("#a855f7"));
        purpleLight.setTranslateX(340);
        purpleLight.setTranslateY(-70);
        purpleLight.setTranslateZ(-150);
        worldRoot.getChildren().addAll(ambient, blueLight, purpleLight);

        for (int i = -6; i <= 6; i++) {
            worldRoot.getChildren().add(neonBox(3, 3, 860, i * 87, 198, 185,
                i % 2 == 0 ? "#3b82f6" : "#a855f7", 0.45));
        }
        for (int i = 0; i < 13; i++) {
            worldRoot.getChildren().add(neonBox(1060, 2, 2, 0, 15 + i * 38, 250,
                i % 2 == 0 ? "#22d3ee" : "#a855f7", 0.30));
        }
        for (int i = 0; i < 38; i++) {
            double x = ((i * 197) % 1060) - 530;
            double y = ((i * 113) % 490) - 210;
            double z = 90 + (i % 7) * 70;
            double size = 10 + (i % 4) * 5;
            Box cube = neonBox(size, size, size, x, y, z,
                new String[]{"#22d3ee", "#a855f7", "#3b82f6"}[i % 3], 0.75);
            cube.setRotate(i * 19.0);
            worldRoot.getChildren().add(cube);
        }
        worldRoot.getChildren().add(neonBox(1300, 8, 920, 0, 255, 170, "#16306a", 0.8));
        return worldRoot;
    }

    /** Creates the arcade's perspective camera, placed and angled the same way as before. */
    static PerspectiveCamera createArcadeCamera() {
        PerspectiveCamera camera = new PerspectiveCamera(true);
        camera.setTranslateZ(CAMERA_Z);
        camera.setTranslateY(CAMERA_Y);
        camera.setFieldOfView(FIELD_OF_VIEW);
        return camera;
    }

    /** Adds a three-point setup: soft ambient fill, a key light from the front, and a rim light. */
    static void addThreePointLighting(Group group, Color keyColor, Color rimColor) {
        group.getChildren().add(new AmbientLight(Color.color(0.36, 0.40, 0.56)));
        PointLight key = new PointLight(keyColor);
        key.setTranslateX(0);
        key.setTranslateY(-320);
        key.setTranslateZ(-260);
        PointLight rim = new PointLight(rimColor);
        rim.setTranslateX(420);
        rim.setTranslateY(-120);
        rim.setTranslateZ(-80);
        group.getChildren().addAll(key, rim);
    }

    /**
     * Returns a framed viewport: the 3D scene clipped to the container's bounds and outlined
     * with a thin cyberpunk border, so 3D geometry never draws over the HUD around it.
     */
    StackPane createViewport(String borderColor) {
        StackPane viewport = new StackPane(subScene);
        subScene.widthProperty().bind(viewport.widthProperty());
        subScene.heightProperty().bind(viewport.heightProperty());
        Rectangle clip = new Rectangle();
        clip.widthProperty().bind(viewport.widthProperty());
        clip.heightProperty().bind(viewport.heightProperty());
        viewport.setClip(clip);
        viewport.setStyle("-fx-border-color: " + borderColor + "; -fx-border-width: 1.5;");
        return viewport;
    }

    SubScene subScene() {
        return subScene;
    }

    Group world() {
        return world;
    }

    /** Sets the point the camera drifts toward, as an offset from the default view. */
    void focusOn(double x, double y) {
        focusX = x;
        focusY = y;
    }

    /** Shakes the camera for a short time. Strength is in scene units and fades out. */
    void shake(double strength, double seconds) {
        if (!effectsEnabled) {
            return;
        }
        shakeStrength = strength;
        shakeTotal = Math.max(0.01, seconds);
        shakeLeft = shakeTotal;
    }

    /** Emits a burst of small colored pieces at a 3D position. */
    void burst(double x, double y, double z, Color color, int count) {
        if (effectsEnabled) {
            particles.burst(x, y, z, color, count);
        }
    }

    /**
     * Turns particles and shake on or off, for the graphics setting. Turning effects off clears
     * any particles already on screen.
     */
    void setEffectsEnabled(boolean enabled) {
        effectsEnabled = enabled;
        if (!enabled) {
            shakeLeft = 0;
            particles.clear();
        }
    }

    /** Advances camera smoothing, shake, and particles by one frame. Call from the game loop. */
    void update(double dt) {
        double ease = Math.min(1.0, dt * FOCUS_EASE);
        cameraX += (focusX - cameraX) * ease;
        cameraY += (focusY - cameraY) * ease;
        double offsetX = 0;
        double offsetY = 0;
        if (effectsEnabled && shakeLeft > 0) {
            shakeLeft = Math.max(0, shakeLeft - dt);
            double fade = shakeLeft / shakeTotal;
            offsetX = (random.nextDouble() * 2 - 1) * shakeStrength * fade;
            offsetY = (random.nextDouble() * 2 - 1) * shakeStrength * fade;
        }
        camera.setTranslateX(cameraX + offsetX);
        camera.setTranslateY(CAMERA_Y + cameraY + offsetY);
        camera.setTranslateZ(CAMERA_Z);
        if (effectsEnabled) {
            particles.update(dt);
        }
    }

    private static Box neonBox(double width, double height, double depth, double x, double y,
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

    /** Fixed pool of small boxes that are reused for particles, so bursts never allocate nodes. */
    private static final class ParticlePool {
        private final Random random;
        private final Deque<Box> idle = new ArrayDeque<>();
        private final List<Particle> active = new ArrayList<>();

        ParticlePool(Group parent, int capacity, Random random) {
            this.random = random;
            for (int i = 0; i < capacity; i++) {
                Box piece = new Box(4, 4, 4);
                piece.setVisible(false);
                parent.getChildren().add(piece);
                idle.add(piece);
            }
        }

        void burst(double x, double y, double z, Color color, int count) {
            PhongMaterial material = new PhongMaterial(color);
            for (int i = 0; i < count && !idle.isEmpty(); i++) {
                Box piece = idle.poll();
                piece.setMaterial(material);
                piece.setTranslateX(x);
                piece.setTranslateY(y);
                piece.setTranslateZ(z);
                piece.setVisible(true);
                active.add(new Particle(piece, 0.45 + random.nextDouble() * 0.35,
                    (random.nextDouble() - 0.5) * 420,
                    -(60 + random.nextDouble() * 240),
                    (random.nextDouble() - 0.5) * 420));
            }
        }

        void update(double dt) {
            Iterator<Particle> iterator = active.iterator();
            while (iterator.hasNext()) {
                Particle particle = iterator.next();
                particle.remaining -= dt;
                if (particle.remaining <= 0) {
                    release(particle, iterator);
                    continue;
                }
                particle.vy += GRAVITY * dt;
                Node piece = particle.piece;
                piece.setTranslateX(piece.getTranslateX() + particle.vx * dt);
                piece.setTranslateY(piece.getTranslateY() + particle.vy * dt);
                piece.setTranslateZ(piece.getTranslateZ() + particle.vz * dt);
                double scale = Math.max(0.05, particle.remaining / particle.life);
                piece.setScaleX(scale);
                piece.setScaleY(scale);
                piece.setScaleZ(scale);
            }
        }

        void clear() {
            for (Particle particle : active) {
                particle.piece.setVisible(false);
                idle.add(particle.piece);
            }
            active.clear();
        }

        private void release(Particle particle, Iterator<Particle> iterator) {
            particle.piece.setVisible(false);
            idle.add(particle.piece);
            iterator.remove();
        }
    }

    private static final class Particle {
        private final Box piece;
        private final double life;
        private final double vx;
        private double vy;
        private final double vz;
        private double remaining;

        private Particle(Box piece, double life, double vx, double vy, double vz) {
            this.piece = piece;
            this.life = life;
            this.remaining = life;
            this.vx = vx;
            this.vy = vy;
            this.vz = vz;
        }
    }
}

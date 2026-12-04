import javafx.scene.Node;
import javafx.scene.paint.Color;
import javafx.scene.paint.PhongMaterial;
import javafx.scene.shape.Box;
import javafx.scene.shape.Cylinder;
import javafx.scene.shape.Sphere;
import javafx.scene.transform.Rotate;

import java.util.List;

/**
 * Themed 3D props for each game's arena. Each game gets its own set of structures inside the
 * shared SubScene, so the nine games no longer share one backdrop.
 *
 * <p>This class is visual only. It never reads or changes game state. The floor top sits at
 * y = 251 in scene units, and props use negative y values above the floor.</p>
 */
final class GameEnvironments {
    private static final double FLOOR_Y = 251;

    private GameEnvironments() {
    }

    /**
     * Adds the props for one game to the list of decorations that the app removes and rebuilds
     * on every screen change. An empty or unknown game ID adds nothing, which keeps the main
     * menu on the shared neon world.
     */
    static void decorate(String gameId, String accent, List<Node> props) {
        switch (gameId) {
            case "bug_hunter" -> bugLab(accent, props);
            case "phishing_detective" -> investigationRoom(props);
            case "hardware_hero" -> assemblyLab(props);
            case "digital_shield" -> defenseCenter(props);
            case "password_master" -> authenticationChamber(accent, props);
            case "packet_delivery" -> networkGrid(props);
            case "java_debugger" -> programmingLab(props);
            case "it_word_rain" -> falling(props);
            case "code_runner" -> skyline(props);
            default -> {
                // No themed props for the main menu or unknown games.
            }
        }
    }

    private static void bugLab(String accent, List<Node> props) {
        for (int i = 0; i < 7; i++) {
            props.add(prop(3, 2, 700, -360 + i * 120, FLOOR_Y - 2, 0, "#22d3ee", 0.45));
        }
        double[][] panels = {{-360, -120, -40}, {-200, -170, 30}, {250, -110, -20}};
        for (double[] p : panels) {
            props.add(prop(150, 90, 4, p[0], p[1], p[2], "#3b82f6", 0.35));
        }
        double[][] bugs = {{-120, 60, 80}, {90, -20, 40}, {300, 90, 120}, {-300, 0, 60}};
        for (double[] b : bugs) {
            props.add(sphere(9, b[0], b[1], b[2], "#ff4d5e", 0.95));
        }
        props.add(prop(300, 6, 6, 0, -220, -60, accent, 0.5));
    }

    private static void investigationRoom(List<Node> props) {
        double[][] emails = {{-330, -90, 60}, {-170, -140, 40}, {40, -110, 80}, {230, -150, 30}};
        for (double[] e : emails) {
            props.add(prop(120, 74, 3, e[0], e[1], e[2], "#a855f7", 0.42));
        }
        Cylinder lens = new Cylinder(38, 4);
        lens.setMaterial(material("#fbbf24", 0.7));
        lens.setRotationAxis(Rotate.X_AXIS);
        lens.setRotate(90);
        lens.setTranslateX(360);
        lens.setTranslateY(-70);
        lens.setTranslateZ(10);
        props.add(lens);
        props.add(prop(180, 6, 6, 360, -40, 10, "#fbbf24", 0.7));
    }

    private static void assemblyLab(List<Node> props) {
        props.add(prop(150, 150, 10, 0, -40, 40, "#16306a", 0.9));
        props.add(prop(90, 90, 14, 0, -40, 30, "#22d3ee", 0.7));
        for (int i = 0; i < 4; i++) {
            props.add(prop(10, 80, 60, -240 + i * 40, 211, -10, "#a855f7", 0.85));
        }
        for (int i = 0; i < 3; i++) {
            Cylinder capacitor = new Cylinder(9, 36);
            capacitor.setMaterial(material("#fbbf24", 0.85));
            capacitor.setTranslateX(230 + i * 36);
            capacitor.setTranslateY(FLOOR_Y - 18);
            capacitor.setTranslateZ(60);
            props.add(capacitor);
        }
    }

    private static void defenseCenter(List<Node> props) {
        props.add(sphere(28, 0, -60, 60, "#22d3ee", 0.85));
        for (int i = 0; i < 8; i++) {
            double angle = Math.toRadians(i * 45);
            double x = Math.cos(angle) * 300;
            double y = Math.sin(angle) * 110 - 60;
            props.add(sphere(12, x, y, 60, i % 2 == 0 ? "#22d3ee" : "#a855f7", 0.9));
            props.add(prop(3, 3, 260, x / 2, y / 2 - 30, 60, "#3b82f6", 0.35));
        }
    }

    private static void authenticationChamber(String accent, List<Node> props) {
        props.add(prop(30, 260, 30, -220, -5, -10, accent, 0.85));
        props.add(prop(30, 260, 30, 220, -5, -10, accent, 0.85));
        props.add(prop(470, 22, 30, 0, -135, -10, accent, 0.9));
        for (int i = 0; i < 5; i++) {
            props.add(sphere(8, -120 + i * 60, -40 + (i % 2) * 20, 40, "#fbbf24", 0.9));
        }
    }

    private static void networkGrid(List<Node> props) {
        for (int row = 0; row < 3; row++) {
            double y = -150 + row * 110;
            props.add(prop(620, 3, 3, 0, y, 40, "#22d3ee", 0.45));
            for (int col = 0; col < 4; col++) {
                props.add(sphere(10, -300 + col * 200, y, 40, "#3b82f6", 0.95));
            }
        }
        props.add(prop(4, 330, 4, -300, -90, 40, "#a855f7", 0.4));
        props.add(prop(4, 330, 4, 300, -90, 40, "#a855f7", 0.4));
    }

    private static void programmingLab(List<Node> props) {
        for (int i = 0; i < 5; i++) {
            double width = 200 + (i % 2) * 40;
            props.add(prop(width, 20, 4, -300 + (i % 2) * 30, -150 + i * 34, 0,
                i % 2 == 0 ? "#22d3ee" : "#a855f7", 0.55));
        }
        props.add(prop(260, 160, 6, 300, -60, 0, "#0f1f45", 0.9));
    }

    private static void falling(List<Node> props) {
        for (int i = 0; i < 9; i++) {
            double x = -420 + i * 105;
            props.add(prop(6, 260, 6, x, -40, -40 + (i % 3) * 50,
                i % 2 == 0 ? "#22d3ee" : "#a855f7", 0.35));
        }
        for (int i = 0; i < 6; i++) {
            props.add(prop(60, 12, 6, -300 + i * 120, -120 + (i % 3) * 60, 20,
                "#fbbf24", 0.6));
        }
    }

    private static void skyline(List<Node> props) {
        for (int i = 0; i < 9; i++) {
            double height = 120 + (i * 37) % 140;
            props.add(prop(70, height, 60, -480 + i * 120, FLOOR_Y - height / 2, -160,
                i % 3 == 0 ? "#1d2b5e" : "#14204a", 0.7));
        }
    }

    private static Box prop(double width, double height, double depth, double x, double y,
                            double z, String color, double opacity) {
        Box box = new Box(width, height, depth);
        box.setMaterial(material(color, opacity));
        box.setTranslateX(x);
        box.setTranslateY(y);
        box.setTranslateZ(z);
        return box;
    }

    private static Sphere sphere(double radius, double x, double y, double z, String color,
                                 double opacity) {
        Sphere sphere = new Sphere(radius);
        sphere.setMaterial(material(color, opacity));
        sphere.setTranslateX(x);
        sphere.setTranslateY(y);
        sphere.setTranslateZ(z);
        return sphere;
    }

    private static PhongMaterial material(String color, double opacity) {
        PhongMaterial material = new PhongMaterial(Color.web(color, opacity));
        material.setSpecularColor(Color.web("#ffffff", opacity * 0.65));
        return material;
    }
}

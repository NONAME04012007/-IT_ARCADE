import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;

final class BugHunterSettings {
    private static final double DEFAULT_HORIZONTAL_SENSITIVITY = 0.32;
    private static final double DEFAULT_VERTICAL_SENSITIVITY = 0.24;
    private static final double DEFAULT_TPP_DISTANCE = 230.0;
    private static final double DEFAULT_CAMERA_SMOOTHING = 9.0;
    private static final double DEFAULT_FPP_HEIGHT = 48.0;

    private double horizontalSensitivity = DEFAULT_HORIZONTAL_SENSITIVITY;
    private double verticalSensitivity = DEFAULT_VERTICAL_SENSITIVITY;
    private double tppDistance = DEFAULT_TPP_DISTANCE;
    private double cameraSmoothing = DEFAULT_CAMERA_SMOOTHING;
    private double fppHeight = DEFAULT_FPP_HEIGHT;
    private BugHunter3DScene.CameraMode defaultCameraMode = BugHunter3DScene.CameraMode.TPP;

    static BugHunterSettings load(Path file) throws IOException {
        BugHunterSettings settings = new BugHunterSettings();
        if (!Files.exists(file)) {
            return settings;
        }

        Properties values = new Properties();
        try (InputStream input = Files.newInputStream(file)) {
            values.load(input);
        }
        try {
            settings.horizontalSensitivity = parse(values, "horizontalSensitivity",
                DEFAULT_HORIZONTAL_SENSITIVITY, 0.05, 1.0);
            settings.verticalSensitivity = parse(values, "verticalSensitivity",
                DEFAULT_VERTICAL_SENSITIVITY, 0.05, 1.0);
            settings.tppDistance = parse(values, "tppDistance", DEFAULT_TPP_DISTANCE, 150, 330);
            settings.cameraSmoothing = parse(values, "cameraSmoothing",
                DEFAULT_CAMERA_SMOOTHING, 2, 15);
            settings.fppHeight = parse(values, "fppHeight", DEFAULT_FPP_HEIGHT, 40, 70);
            settings.defaultCameraMode = BugHunter3DScene.CameraMode.valueOf(
                values.getProperty("defaultCameraMode", "TPP"));
        } catch (IllegalArgumentException error) {
            throw new IOException("Invalid Bug Hunter settings in " + file, error);
        }
        return settings;
    }

    void save(Path file) throws IOException {
        Files.createDirectories(file.toAbsolutePath().normalize().getParent());
        Properties values = new Properties();
        values.setProperty("horizontalSensitivity", Double.toString(horizontalSensitivity));
        values.setProperty("verticalSensitivity", Double.toString(verticalSensitivity));
        values.setProperty("tppDistance", Double.toString(tppDistance));
        values.setProperty("cameraSmoothing", Double.toString(cameraSmoothing));
        values.setProperty("fppHeight", Double.toString(fppHeight));
        values.setProperty("defaultCameraMode", defaultCameraMode.name());
        try (OutputStream output = Files.newOutputStream(file)) {
            values.store(output, "IT ARCADE Bug Hunter settings");
        }
    }

    double horizontalSensitivity() { return horizontalSensitivity; }
    double verticalSensitivity() { return verticalSensitivity; }
    double tppDistance() { return tppDistance; }
    double cameraSmoothing() { return cameraSmoothing; }
    double fppHeight() { return fppHeight; }
    BugHunter3DScene.CameraMode defaultCameraMode() { return defaultCameraMode; }

    void setHorizontalSensitivity(double value) {
        horizontalSensitivity = requireRange("horizontal sensitivity", value, 0.05, 1.0);
    }

    void setVerticalSensitivity(double value) {
        verticalSensitivity = requireRange("vertical sensitivity", value, 0.05, 1.0);
    }

    void setTppDistance(double value) {
        tppDistance = requireRange("third-person distance", value, 150, 330);
    }

    void setCameraSmoothing(double value) {
        cameraSmoothing = requireRange("camera smoothing", value, 2, 15);
    }

    void setFppHeight(double value) {
        fppHeight = requireRange("first-person camera height", value, 40, 70);
    }

    void setDefaultCameraMode(BugHunter3DScene.CameraMode value) {
        if (value == null) {
            throw new IllegalArgumentException("Camera mode is required.");
        }
        defaultCameraMode = value;
    }

    private static double parse(Properties values, String key, double fallback,
                                double min, double max) {
        String text = values.getProperty(key);
        return text == null ? fallback : requireRange(key, Double.parseDouble(text), min, max);
    }

    private static double requireRange(String name, double value, double min, double max) {
        if (!Double.isFinite(value) || value < min || value > max) {
            throw new IllegalArgumentException(name + " must be between " + min + " and " + max + ".");
        }
        return value;
    }
}

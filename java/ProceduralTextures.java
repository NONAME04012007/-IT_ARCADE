import javafx.scene.image.PixelWriter;
import javafx.scene.image.WritableImage;
import javafx.scene.paint.Color;
import javafx.scene.paint.PhongMaterial;

import java.util.EnumMap;
import java.util.Map;

/**
 * Procedural surface maps for the 3D arcade. Each kind is generated once into four
 * WritableImage maps (diffuse, self-illumination, bump, specular) and cached, so later scenes
 * reuse them and load without image files.
 */
final class ProceduralTextures {
    /** The surface looks used across the arcade. */
    enum Kind { CIRCUIT, BRUSHED_METAL, CITY_WINDOWS, HEX_SHIELD, SERVER_LEDS, BUG_CARAPACE }

    /** Width and height of every generated map, in pixels. */
    static final int SIZE = 128;

    /** The four maps for one surface kind, ready for a PhongMaterial. */
    record Maps(WritableImage diffuse, WritableImage selfIllumination,
                WritableImage bump, WritableImage specular) {
    }

    private static final Color NAVY_DARK = Color.web("#0b1530");
    private static final Color TRACE = Color.web("#1e3a5f");
    private static final Color CYAN = Color.web("#00F0FF");
    private static final Color MAGENTA = Color.web("#FF2A85");
    private static final Color EMERALD = Color.web("#00FF9D");
    private static final Color AMBER = Color.web("#FFB800");
    private static final Color STEEL_DARK = Color.web("#2a3350");
    private static final Color STEEL_LIGHT = Color.web("#5a6a8a");
    private static final Color RACK = Color.web("#101820");
    private static final Color HEX_DARK = Color.web("#0b2a24");
    private static final Color LIT_WINDOW = Color.web("#1d2b5e");
    private static final Color UNLIT_WINDOW = Color.web("#0c1224");
    private static final Color BUG_SHELL = Color.web("#11152f");
    private static final Color BUG_PLATE = Color.web("#25345c");

    private static final Map<Kind, Maps> CACHE = new EnumMap<>(Kind.class);

    private ProceduralTextures() {
    }

    /** Returns the cached maps for a kind, building them on first use. */
    static synchronized Maps get(Kind kind) {
        return CACHE.computeIfAbsent(kind, ProceduralTextures::build);
    }

    /** Builds every kind up front, so the first scene does not pay the generation cost. */
    static void preloadAll() {
        for (Kind kind : Kind.values()) {
            get(kind);
        }
    }

    /** Returns a new PhongMaterial that uses the cached maps for a kind. */
    static PhongMaterial material(Kind kind) {
        Maps maps = get(kind);
        PhongMaterial material = new PhongMaterial(Color.WHITE);
        material.setDiffuseMap(maps.diffuse());
        material.setSelfIlluminationMap(maps.selfIllumination());
        material.setBumpMap(maps.bump());
        material.setSpecularMap(maps.specular());
        return material;
    }

    private static Maps build(Kind kind) {
        WritableImage diffuse = new WritableImage(SIZE, SIZE);
        WritableImage selfIllumination = new WritableImage(SIZE, SIZE);
        WritableImage bump = new WritableImage(SIZE, SIZE);
        WritableImage specular = new WritableImage(SIZE, SIZE);
        PixelWriter diffuseWriter = diffuse.getPixelWriter();
        PixelWriter emissiveWriter = selfIllumination.getPixelWriter();
        PixelWriter bumpWriter = bump.getPixelWriter();
        PixelWriter specularWriter = specular.getPixelWriter();
        for (int y = 0; y < SIZE; y++) {
            for (int x = 0; x < SIZE; x++) {
                Texel texel = texel(kind, x, y);
                diffuseWriter.setColor(x, y, texel.diffuse());
                emissiveWriter.setColor(x, y, texel.emissive());
                bumpWriter.setColor(x, y, Color.gray(texel.bump()));
                specularWriter.setColor(x, y, Color.gray(texel.specular()));
            }
        }
        return new Maps(diffuse, selfIllumination, bump, specular);
    }

    private record Texel(Color diffuse, Color emissive, double bump, double specular) {
    }

    private static Texel texel(Kind kind, int x, int y) {
        return switch (kind) {
            case CIRCUIT -> circuit(x, y);
            case BRUSHED_METAL -> brushedMetal(x, y);
            case CITY_WINDOWS -> cityWindows(x, y);
            case HEX_SHIELD -> hexShield(x, y);
            case SERVER_LEDS -> serverLeds(x, y);
            case BUG_CARAPACE -> bugCarapace(x, y);
        };
    }

    private static Texel bugCarapace(int x, int y) {
        boolean seam = x % 32 < 2 || y % 32 < 2;
        if (seam) {
            return new Texel(BUG_SHELL, Color.BLACK, 0.18, 0.45);
        }
        boolean trace = (x + y * 3) % 29 < 3 && x % 16 > 4;
        if (trace) {
            Color glow = (x / 8 + y / 8) % 2 == 0 ? CYAN : MAGENTA;
            return new Texel(BUG_PLATE, glow, 0.72, 0.95);
        }
        boolean plate = x % 16 < 2 || y % 16 < 2;
        return new Texel(plate ? BUG_PLATE : BUG_SHELL,
            Color.BLACK, plate ? 0.62 : 0.25, plate ? 0.75 : 0.35);
    }

    private static Texel circuit(int x, int y) {
        boolean trace = x % 16 == 8 || y % 16 == 8;
        boolean node = x % 16 == 8 && y % 16 == 8;
        boolean pulse = trace && (x + y) % 24 < 3;
        if (node) {
            return new Texel(TRACE, CYAN, 0.9, 0.9);
        }
        if (trace) {
            return new Texel(TRACE, pulse ? CYAN : Color.BLACK, 0.85, 0.85);
        }
        return new Texel(NAVY_DARK, Color.BLACK, 0.25 + 0.15 * noise(x, y, 1), 0.15);
    }

    private static Texel brushedMetal(int x, int y) {
        double streak = noise(x / 6, y, 3);
        Color diffuse = STEEL_DARK.interpolate(STEEL_LIGHT, 0.3 + 0.6 * streak);
        return new Texel(diffuse, Color.BLACK, 0.3 + 0.4 * streak, 0.45 + 0.4 * streak);
    }

    private static Texel cityWindows(int x, int y) {
        int cellX = x / 12;
        int cellY = y / 12;
        boolean window = x % 12 >= 3 && x % 12 <= 8 && y % 12 >= 3 && y % 12 <= 8;
        if (!window) {
            return new Texel(UNLIT_WINDOW, Color.BLACK, 0.1, 0.1);
        }
        boolean lit = noise(cellX, cellY, 7) > 0.55;
        if (!lit) {
            return new Texel(UNLIT_WINDOW, Color.BLACK, 0.2, 0.5);
        }
        Color glow = (cellX + cellY) % 2 == 0 ? CYAN : MAGENTA;
        return new Texel(LIT_WINDOW, glow, 0.2, 0.7);
    }

    private static Texel hexShield(int x, int y) {
        double dx = (x % 16) - 8;
        double dy = (y % 16) - 8;
        double distance = Math.sqrt(dx * dx + dy * dy);
        boolean rim = distance >= 6 && distance <= 7.5;
        if (rim) {
            return new Texel(HEX_DARK, EMERALD, 0.8, 0.9);
        }
        return new Texel(HEX_DARK, Color.BLACK, 0.2, 0.3);
    }

    private static Texel serverLeds(int x, int y) {
        boolean seam = x % 32 < 2;
        boolean led = x % 8 == 4 && y % 8 == 4;
        if (seam) {
            return new Texel(RACK, Color.BLACK, 0.9, 0.3);
        }
        if (led) {
            Color color = noise(x / 8, y / 8, 11) > 0.5 ? EMERALD : AMBER;
            return new Texel(RACK, color, 0.4, 0.8);
        }
        return new Texel(RACK, Color.BLACK, 0.4, 0.5);
    }

    /** Deterministic pseudo-random value in [0, 1] for a grid cell, so maps are repeatable. */
    private static double noise(int x, int y, int seed) {
        int hash = x * 374761393 + y * 668265263 + seed * 982451653;
        hash = (hash ^ (hash >>> 13)) * 1274126177;
        return ((hash ^ (hash >>> 16)) & 0xffff) / 65535.0;
    }
}

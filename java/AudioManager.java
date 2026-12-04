import javax.sound.sampled.AudioInputStream;
import javax.sound.sampled.AudioSystem;
import javax.sound.sampled.Clip;
import javax.sound.sampled.FloatControl;
import javax.sound.sampled.LineUnavailableException;
import javax.sound.sampled.UnsupportedAudioFileException;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Plays looping background music and short sound effects from the assets folder.
 *
 * <p>Audio is optional. A missing, unreadable, or unsupported file is skipped and reported once
 * on stderr, so gameplay is never blocked by sound. Volumes come from data/settings.json
 * (master_volume, music_volume, sfx_volume) and can be muted at runtime.</p>
 */
public final class AudioManager {
    /** Short one-shot sound effects, mapped to files in assets/sounds. */
    public enum Sfx {
        CLICK("click"), CORRECT("correct"), WRONG("wrong"), CONFIRM("confirm"),
        UNLOCK("unlock"), LEVEL_UP("levelup"), GAME_OVER("gameover"), HIT("hit"),
        CAPTURE("capture"), PLACE("place"), TYPE("type"), ALARM("alarm"), SWING("swing");

        private final String file;

        Sfx(String file) {
            this.file = file;
        }
    }

    /** Music track names, matching the file names in assets/music (without .wav). */
    public static final String MENU = "menu";

    private static final double DEFAULT_MASTER = 0.8;
    private static final double DEFAULT_MUSIC = 0.5;
    private static final double DEFAULT_SFX = 0.8;
    private static final Pattern NUMBER_PATTERN =
        Pattern.compile("\"%s\"\\s*:\\s*(-?[0-9]+(?:\\.[0-9]+)?)");

    private final Path assetsDirectory;
    private final double masterVolume;
    private final double musicVolume;
    private final double sfxVolume;
    private final Map<String, Clip> musicClips = new HashMap<>();
    private final Map<Sfx, Clip> sfxClips = new HashMap<>();
    private final Set<String> reportedProblems = new HashSet<>();
    private Clip currentMusic;
    private String currentMusicName;
    private boolean muted;

    public AudioManager(Path assetsDirectory, double masterVolume, double musicVolume, double sfxVolume) {
        this.assetsDirectory = assetsDirectory;
        this.masterVolume = clamp(masterVolume);
        this.musicVolume = clamp(musicVolume);
        this.sfxVolume = clamp(sfxVolume);
    }

    /**
     * Builds an audio manager from the saved settings file. Missing or malformed settings fall
     * back to the defaults, so a damaged file never prevents the game from starting.
     */
    public static AudioManager fromSettings(Path assetsDirectory, Path settingsFile) {
        String json = "";
        try {
            if (Files.isRegularFile(settingsFile)) {
                json = Files.readString(settingsFile);
            }
        } catch (IOException | SecurityException ignored) {
            // Fall back to defaults below.
        }
        return new AudioManager(
            assetsDirectory,
            readNumber(json, "master_volume", DEFAULT_MASTER),
            readNumber(json, "music_volume", DEFAULT_MUSIC),
            readNumber(json, "sfx_volume", DEFAULT_SFX));
    }

    /** Assets folder: IT_ARCADE_ASSETS if set, otherwise "assets" relative to the working directory. */
    public static Path defaultAssetsDirectory() {
        String configured = System.getenv("IT_ARCADE_ASSETS");
        return configured == null || configured.isBlank()
            ? Paths.get("assets").toAbsolutePath().normalize()
            : Paths.get(configured).toAbsolutePath().normalize();
    }

    /** Starts looping a music track. Calling it with the track already playing does nothing. */
    public void playMusic(String name) {
        if (name == null || (name.equals(currentMusicName) && currentMusic != null && currentMusic.isActive())) {
            return;
        }
        stopMusic();
        Clip clip = musicClips.containsKey(name)
            ? musicClips.get(name)
            : loadClip(assetsDirectory.resolve("music").resolve(name + ".wav"));
        musicClips.put(name, clip);
        if (clip == null) {
            return;
        }
        currentMusic = clip;
        currentMusicName = name;
        clip.setFramePosition(0);
        applyVolume(clip, musicLevel());
        clip.loop(Clip.LOOP_CONTINUOUSLY);
    }

    /** Stops the current music track, if one is playing. */
    public void stopMusic() {
        if (currentMusic != null) {
            currentMusic.stop();
        }
        currentMusic = null;
        currentMusicName = null;
    }

    /** Plays a one-shot sound effect. Plays again from the start if it is already sounding. */
    public void play(Sfx effect) {
        if (effect == null) {
            return;
        }
        Clip clip = sfxClips.containsKey(effect)
            ? sfxClips.get(effect)
            : loadClip(assetsDirectory.resolve("sounds").resolve(effect.file + ".wav"));
        sfxClips.put(effect, clip);
        if (clip == null) {
            return;
        }
        clip.stop();
        clip.setFramePosition(0);
        applyVolume(clip, sfxLevel());
        clip.start();
    }

    /** Toggles mute for music and sound effects and returns the new muted state. */
    public boolean toggleMute() {
        muted = !muted;
        if (currentMusic != null) {
            applyVolume(currentMusic, musicLevel());
        }
        return muted;
    }

    public boolean isMuted() {
        return muted;
    }

    /** Releases every loaded clip. Call when the application closes. */
    public void close() {
        stopMusic();
        for (Clip clip : musicClips.values()) {
            closeQuietly(clip);
        }
        for (Clip clip : sfxClips.values()) {
            closeQuietly(clip);
        }
        musicClips.clear();
        sfxClips.clear();
    }

    private double musicLevel() {
        return muted ? 0 : masterVolume * musicVolume;
    }

    private double sfxLevel() {
        return muted ? 0 : masterVolume * sfxVolume;
    }

    private Clip loadClip(Path file) {
        if (!Files.isRegularFile(file)) {
            reportOnce(file.getFileName().toString(), "missing audio file " + file);
            return null;
        }
        try (AudioInputStream stream = AudioSystem.getAudioInputStream(file.toFile())) {
            Clip clip = AudioSystem.getClip();
            clip.open(stream);
            return clip;
        } catch (UnsupportedAudioFileException | IOException | LineUnavailableException
                 | IllegalArgumentException | SecurityException error) {
            reportOnce(file.getFileName().toString(), "audio unavailable (" + error.getMessage() + ")");
            return null;
        }
    }

    private void applyVolume(Clip clip, double linear) {
        if (!clip.isControlSupported(FloatControl.Type.MASTER_GAIN)) {
            return;
        }
        FloatControl gain = (FloatControl) clip.getControl(FloatControl.Type.MASTER_GAIN);
        gain.setValue(toDecibels(linear, gain));
    }

    private void reportOnce(String key, String message) {
        if (reportedProblems.add(key)) {
            System.err.println("[IT ARCADE audio] " + message + "; continuing without it.");
        }
    }

    private static void closeQuietly(Clip clip) {
        if (clip != null) {
            clip.stop();
            clip.close();
        }
    }

    private static float toDecibels(double linear, FloatControl control) {
        if (linear <= 0.0001) {
            return control.getMinimum();
        }
        float decibels = (float) (20.0 * Math.log10(Math.min(1.0, linear)));
        return Math.max(control.getMinimum(), Math.min(control.getMaximum(), decibels));
    }

    private static double readNumber(String json, String key, double fallback) {
        Matcher matcher = Pattern.compile(NUMBER_PATTERN.pattern().formatted(Pattern.quote(key))).matcher(json);
        if (matcher.find()) {
            try {
                return clamp(Double.parseDouble(matcher.group(1)));
            } catch (NumberFormatException ignored) {
                return fallback;
            }
        }
        return fallback;
    }

    private static double clamp(double value) {
        return Math.max(0.0, Math.min(1.0, value));
    }
}

import java.util.HashSet;
import java.util.Set;

public final class CodeRunnerGame extends ArcadeGame {
    private static final double GRAVITY = 38.0;
    private static final double JUMP_SPEED = 16.0;
    private static final double[] CHECKPOINTS = {0, 35, 65};
    private static final double[] COLLECTIBLES = {12, 31, 56, 83};
    private static final int[] ITEM_POINTS = {10, 25, 40, 60};
    private final Set<Integer> passedHazards = new HashSet<>();
    private final Set<Integer> collectedItems = new HashSet<>();
    private double progress;
    private double checkpoint;
    private double height;
    private double verticalSpeed;
    private double coyoteSeconds;
    private double jumpBufferSeconds;
    private double invulnerabilitySeconds;
    private boolean grounded = true;
    private boolean jumpWasDown;

    public CodeRunnerGame() {
        super(GameCatalog.get("code_runner"));
    }

    @Override
    public int questionCount() {
        return 1;
    }

    public double progress() {
        return progress;
    }

    public double height() {
        return Math.max(0, height);
    }

    public boolean jumping() {
        return !grounded;
    }

    public int collectedCount() {
        return collectedItems.size();
    }

    public boolean step(double seconds, int direction, boolean jump) {
        ensureStarted();
        if (finished || lives <= 0) {
            return finished;
        }
        double dt = Math.max(0, Math.min(seconds, 0.1));
        boolean jumpPressed = jump && !jumpWasDown;
        jumpWasDown = jump;
        if (jumpPressed) {
            jumpBufferSeconds = 0.12;
        } else {
            jumpBufferSeconds = Math.max(0, jumpBufferSeconds - dt);
        }
        invulnerabilitySeconds = Math.max(0, invulnerabilitySeconds - dt);
        coyoteSeconds = grounded ? 0.12 : Math.max(0, coyoteSeconds - dt);

        if (jumpBufferSeconds > 0 && (grounded || coyoteSeconds > 0)) {
            verticalSpeed = JUMP_SPEED;
            grounded = false;
            coyoteSeconds = 0;
            jumpBufferSeconds = 0;
        }

        double speed = difficulty == 2 ? 19 : difficulty == 1 ? 22 : 25;
        double previousProgress = progress;
        progress = Math.max(0, Math.min(100, progress + direction * speed * dt));
        updateCheckpoint();
        collectItems(previousProgress, progress);

        boolean wasInGap = inGap(previousProgress);
        boolean inGap = inGap(progress);
        if (grounded && inGap) {
            grounded = false;
            verticalSpeed = 0;
        }
        verticalSpeed -= GRAVITY * dt;
        height += verticalSpeed * dt;
        if (!inGap && height <= 0) {
            height = 0;
            verticalSpeed = 0;
            grounded = true;
        } else if (wasInGap && !inGap && height <= 0) {
            height = 0;
            verticalSpeed = 0;
            grounded = true;
        }
        if (height < -4) {
            loseLife();
        }
        if (lives > 0) {
            hitHazards(previousProgress);
        }

        if (progress >= 100 && lives > 0) {
            progress = 100;
            levelScore += 100 + lives * 50;
            correctAnswers = 1;
            questionIndex = 1;
            finished = true;
        } else if (lives <= 0) {
            questionIndex = 1;
            finished = true;
        }
        return finished;
    }

    @Override
    public AnswerResult submit(String answer) {
        throw new UnsupportedOperationException("Run and jump to play Code Runner.");
    }

    @Override
    public GameResult result() {
        ensureStarted();
        if (!finished) {
            throw new IllegalStateException("Reach the gate or use all lives before requesting results.");
        }
        boolean passed = progress >= 100 && lives > 0;
        return new GameResult(passed, levelScore, passed ? 1 : 0, 1, lives,
            levelInfo().lesson());
    }

    @Override
    protected void resetGameMode() {
        progress = 0;
        checkpoint = 0;
        height = 0;
        verticalSpeed = 0;
        coyoteSeconds = 0;
        jumpBufferSeconds = 0;
        invulnerabilitySeconds = 0;
        grounded = true;
        jumpWasDown = false;
        passedHazards.clear();
        collectedItems.clear();
    }

    private void updateCheckpoint() {
        for (double point : CHECKPOINTS) {
            if (progress >= point) {
                checkpoint = point;
            }
        }
    }

    private void collectItems(double previous, double current) {
        for (int i = 0; i < COLLECTIBLES.length; i++) {
            double item = COLLECTIBLES[i];
            if (previous < item && current >= item && collectedItems.add(i)) {
                levelScore += ITEM_POINTS[i];
            }
        }
    }

    private void hitHazards(double previous) {
        if (invulnerabilitySeconds > 0 || progress <= previous) {
            return;
        }
        for (int i = 0; i < hazardPositions().length; i++) {
            double hazard = hazardPositions()[i];
            if (previous < hazard && progress >= hazard && passedHazards.add(i)) {
                if (height >= 1.1) {
                    levelScore += 100;
                    continue;
                }
                loseLife();
                return;
            }
        }
    }

    private void loseLife() {
        lives--;
        levelScore = Math.max(0, levelScore - 25);
        if (lives > 0) {
            progress = checkpoint;
            height = 0;
            verticalSpeed = 0;
            grounded = true;
            invulnerabilitySeconds = 1.0;
        } else {
            lives = 0;
        }
    }

    private double[] hazardPositions() {
        double[] base = switch (level) {
            case 1 -> new double[]{22, 48, 74};
            case 2 -> new double[]{18, 42, 64, 82};
            case 3 -> new double[]{21, 44, 70, 88};
            case 4 -> new double[]{18, 36, 57, 78, 91};
            default -> new double[]{16, 34, 52, 69, 86};
        };
        return base;
    }

    private boolean inGap(double position) {
        double[] gaps = switch (level) {
            case 1 -> new double[]{17, 19.5, 37, 39.5, 61, 63.5};
            case 2 -> new double[]{13, 15.5, 31, 33.5, 57, 59.5, 76, 78.5};
            case 3 -> new double[]{14, 16.5, 29, 31.5, 50, 52.5, 75, 77.5};
            case 4 -> new double[]{14, 16.5, 41, 43.5, 67, 69.5, 84, 86.5};
            default -> new double[]{12, 14.5, 27, 29.5, 47, 49.5, 73, 75.5, 89, 91.5};
        };
        double gapScale = difficulty == 2 ? 1.12 : difficulty == 1 ? 1.0 : 0.85;
        for (int i = 0; i < gaps.length; i += 2) {
            double center = (gaps[i] + gaps[i + 1]) / 2;
            double halfWidth = (gaps[i + 1] - gaps[i]) * gapScale / 2;
            if (Math.abs(position - center) <= halfWidth) {
                return true;
            }
        }
        return false;
    }
}

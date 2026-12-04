# Java architecture

- `pom.xml` is the project build. It compiles JavaFX sources from `java/` and JUnit tests from
  `java-test/`.
- `ITArcadeApp` owns JavaFX screens, the 3D neon world, input, and the active game loop.
- `GameCatalog` holds the nine game definitions, level lessons, prompts, and game modes.
- `GameFactory` creates the concrete game model for a game ID.
- `ArcadeGame` owns shared level lifecycle, timer, score, lives, and results behavior.
- `QuizArcadeGame` provides shared challenge progression for quiz-style games; specialized models
  implement game-specific rules.
- `ItWordRainGame` and `WordRainEngine` provide falling-word typing, scoring, accuracy, and lives.
- `CodeRunnerGame` provides the runner model and receives movement/jump input from JavaFX.
- `PlayerAccountService` encapsulates account registration, authentication, and account updates.
- `PlayerProgress` persists per-player scores, level unlocks, difficulty, and completion state.

The project uses the default Java package to keep the current source layout compatible with the
Maven configuration. Maven is the project build and test system.

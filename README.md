# IT ARCADE

IT ARCADE is a JavaFX 3D educational arcade with nine IT-themed games, five levels per game,
three difficulty settings, player accounts, and saved progress. The Java application is launched
through Maven.

## Requirements

- JDK 21 or newer
- Maven 3.9 or newer

## Run

From the project directory:

```powershell
mvn javafx:run
```

To run the Java tests:

```powershell
mvn test
```

Maven downloads JavaFX and test dependencies on the first run. Player account and progress data
are stored under `data/` by default. Set `IT_ARCADE_DATA` to use another writable directory.

## Online accounts and progress

The JavaFX app requires an online sign-in or registration before opening the arcade. It uses
`IT_ARCADE_API_URL` as the account API base URL; for local development it defaults to
`http://127.0.0.1:8080`.

Build and run the backend in a second terminal:

```powershell
mvn -f backend\pom.xml package
$env:IT_ARCADE_SERVER_DATA = "backend-data"
$env:PORT = "8080"
java -jar backend\target\it-arcade-online-backend-1.0.0.jar
```

Then start the arcade:

```powershell
$env:IT_ARCADE_API_URL = "http://127.0.0.1:8080"
mvn javafx:run
```

For accounts shared across devices, deploy the backend on a host with persistent storage, put
an HTTPS reverse proxy in front of it, and set `IT_ARCADE_API_URL` on each arcade installation
to the resulting `https://` URL. Configure the backend host with `IT_ARCADE_HOST=0.0.0.0`,
the host-provided `PORT`, and `IT_ARCADE_SERVER_DATA` pointing to its persistent disk. The
backend itself serves plain HTTP and must not be exposed directly to the public internet.
Remote HTTP account URLs are rejected by the client; plain HTTP is allowed only for loopback
development.

The included backend stores salted PBKDF2 password hashes and account progress on disk. It is
designed for a single backend instance with a persistent data directory; it is not a hosted
service and does not provide multi-instance database replication. Session tokens are kept in
server memory, so players sign in again after a backend restart. Existing local-only account
and progress files are left untouched; new online accounts start with their own progress.
The profile keeps level starts, completed levels, and best scores separately for each account.

Bug Hunter camera and mouse options are available from the in-game pause menu under
**BUG HUNTER SETTINGS**. Preferences are saved to `data/bug-hunter-settings.properties`.
They include horizontal/vertical mouse sensitivity, third-person camera distance and smoothing,
first-person eye height, and the default camera mode.

## Games

1. **Bug Hunter** — software defects and debugging
2. **Phishing Detective** — email safety and phishing clues
3. **Hardware Hero** — computer components and compatibility
4. **Digital Shield** — network defense and access control
5. **Password Master** — passwords and authentication
6. **Packet Delivery** — networking and routing
7. **Java Debugger** — Java syntax, logic, and debugging
8. **IT Word Rain** — IT vocabulary typing
9. **Code Runner** — an IT-themed platform course

The JavaFX interface uses a neon 3D arcade backdrop. Each game has five levels, a lesson, score
tracking, difficulty selection, and a results flow.

## Object-oriented design

The application uses Java classes, constructors, encapsulated state, inheritance, and polymorphism:

- `ArcadeGame` defines shared level, score, timer, and result behavior.
- Game-specific classes extend `ArcadeGame` or `QuizArcadeGame` and provide their own behavior.
- `GameFactory` creates a game by ID, and the UI works with the shared `ArcadeGame` type.
- `OnlineAccountClient` handles remote sign-in, account management, and progress sync.
- `OnlineAccountServer` provides the standalone account API and persists per-account data.
- `PlayerProgress` caches level completion and best scores locally while cloud sync is active.

The JavaFX/Maven project is the only application and test path.

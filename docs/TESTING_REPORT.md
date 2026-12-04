# Java testing

Run the Java test suite from the project directory:

```powershell
mvn test
```

Tests cover the nine-game catalog and factory, game progression and scoring, typing and runner
models, account authentication and account updates, and persistence/migration of player progress.

The tests compile the JavaFX application but do not validate its rendered appearance on every
display or operating system. Verify the JavaFX window and input behavior on the target machine with:

```powershell
mvn javafx:run
```

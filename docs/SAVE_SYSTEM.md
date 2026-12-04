# Save system

The Java application stores the account registry in `data/accounts.properties`. Each player's
progress is stored in `arcade-progress.properties`, using Java `Properties` format.

`PlayerProgress` writes through a temporary file and an atomic move when the filesystem supports
it. Existing legacy JSON profile and score files are imported when creating a player's first
properties save. Set `IT_ARCADE_DATA` to choose another writable data directory.

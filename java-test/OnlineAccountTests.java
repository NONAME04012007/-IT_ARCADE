import java.io.ByteArrayInputStream;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Properties;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import static org.junit.jupiter.api.Assertions.*;

class OnlineAccountTests {
    @TempDir
    Path tempDirectory;

    @Test
    void progressIsAccountScopedAndMergesBestScoresAcrossDevices() throws Exception {
        try (OnlineAccountServer server = new OnlineAccountServer(0, tempDirectory)) {
            server.start();
            OnlineAccountClient client = client(server);
            OnlineAccountClient.Session ada = client.register("ada_player", "strong-passphrase");
            OnlineAccountClient.Session grace = client.register("grace_user", "another-passphrase");

            client.uploadProgress(ada, properties(
                "player.name=Ada\nbug_hunter.best.1=120\n"
                    + "bug_hunter.completed.1=true\nbug_hunter.unlocked=2\n"
                    + "bug_hunter.attempts.device_a=3\n"));
            assertTrue(client.downloadProgress(grace).isEmpty());

            Path secondDevice = tempDirectory.resolve("second-device.properties");
            Files.write(secondDevice, properties(
                "player.name=Ada\nbug_hunter.best.1=240\nbug_hunter.best.2=100\n"
                    + "bug_hunter.unlocked=3\nbug_hunter.attempts.device_b=4\n"));
            client.syncProgress(ada, secondDevice);

            Properties merged = new Properties();
            merged.load(new ByteArrayInputStream(client.downloadProgress(ada).orElseThrow()));
            assertEquals("240", merged.getProperty("bug_hunter.best.1"));
            assertEquals("100", merged.getProperty("bug_hunter.best.2"));
            assertEquals("true", merged.getProperty("bug_hunter.completed.1"));
            assertEquals("3", merged.getProperty("bug_hunter.unlocked"));
            assertEquals("3", merged.getProperty("bug_hunter.attempts.device_a"));
            assertEquals("4", merged.getProperty("bug_hunter.attempts.device_b"));
            assertFalse(Files.readString(tempDirectory.resolve("accounts.properties"))
                .contains("strong-passphrase"));
        }
    }

    @Test
    void registeredAccountsAndProgressSurviveServerRestart() throws Exception {
        OnlineAccountClient.Session original;
        try (OnlineAccountServer server = new OnlineAccountServer(0, tempDirectory)) {
            server.start();
            OnlineAccountClient client = client(server);
            original = client.register("restart_user", "restart-passphrase");
            client.uploadProgress(original, properties("bug_hunter.best.1=90\n"));
        }

        try (OnlineAccountServer restarted = new OnlineAccountServer(0, tempDirectory)) {
            restarted.start();
            OnlineAccountClient client = client(restarted);
            OnlineAccountClient.Session signedIn =
                client.login("restart_user", "restart-passphrase");
            assertEquals(original.accountId(), signedIn.accountId());
            Properties progress = new Properties();
            progress.load(new ByteArrayInputStream(
                client.downloadProgress(signedIn).orElseThrow()));
            assertEquals("90", progress.getProperty("bug_hunter.best.1"));
        }
    }

    @Test
    void passwordChangeKeepsCurrentSessionAndLogoutRevokesIt() throws Exception {
        try (OnlineAccountServer server = new OnlineAccountServer(0, tempDirectory)) {
            server.start();
            OnlineAccountClient client = client(server);
            OnlineAccountClient.Session session =
                client.register("secure_user", "first-passphrase");
            client.changePassword(session, "second-passphrase");

            assertTrue(client.downloadProgress(session).isEmpty());
            assertThrows(java.io.IOException.class,
                () -> client.login("secure_user", "first-passphrase"));
            assertEquals(session.accountId(),
                client.login("secure_user", "second-passphrase").accountId());
            client.logout(session);
            assertThrows(java.io.IOException.class, () -> client.downloadProgress(session));
        }
    }

    @Test
    void accountRenameAndDeletionStayScopedToTheSignedInPlayer() throws Exception {
        try (OnlineAccountServer server = new OnlineAccountServer(0, tempDirectory)) {
            server.start();
            OnlineAccountClient client = client(server);
            OnlineAccountClient.Session owner =
                client.register("owner_user", "owner-passphrase");
            OnlineAccountClient.Session other =
                client.register("other_user", "other-passphrase");

            OnlineAccountClient.Session renamed = client.rename(owner, "new_owner");
            assertEquals("new_owner", renamed.username());
            client.deleteAccount(renamed);

            assertThrows(java.io.IOException.class,
                () -> client.login("new_owner", "owner-passphrase"));
            assertTrue(client.downloadProgress(other).isEmpty());
            assertEquals(other.accountId(),
                client.login("other_user", "other-passphrase").accountId());
        }
    }

    @Test
    void nonLoopbackAccountUrlsRequireHttps() {
        assertThrows(IllegalArgumentException.class,
            () -> new OnlineAccountClient("http://accounts.example.com"));
        assertDoesNotThrow(() -> new OnlineAccountClient("https://accounts.example.com"));
        assertDoesNotThrow(() -> new OnlineAccountClient("http://127.0.0.1:8080"));
    }

    private OnlineAccountClient client(OnlineAccountServer server) {
        return new OnlineAccountClient(URI.create("http://127.0.0.1:" + server.port()).toString());
    }

    private byte[] properties(String text) {
        return text.getBytes(StandardCharsets.ISO_8859_1);
    }
}

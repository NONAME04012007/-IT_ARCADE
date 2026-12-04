import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Duration;
import java.util.Base64;
import java.util.HashSet;
import java.util.Optional;
import java.util.regex.Pattern;
import java.util.Properties;
import java.util.Set;

public final class OnlineAccountClient {
    private static final int MAX_PROGRESS_BYTES = 65_536;
    private static final Pattern ACCOUNT_ID =
        Pattern.compile("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");
    private static final Pattern USERNAME = Pattern.compile("[A-Za-z0-9_-]{3,16}");
    private static final Pattern SESSION_TOKEN = Pattern.compile("[A-Za-z0-9_-]{43}");
    private final URI baseUri;
    private final HttpClient http;

    public OnlineAccountClient() {
        this(System.getenv().getOrDefault("IT_ARCADE_API_URL", "http://127.0.0.1:8080"));
    }

    public OnlineAccountClient(String baseUrl) {
        if (baseUrl == null || baseUrl.isBlank()) {
            throw new IllegalArgumentException("Set IT_ARCADE_API_URL to the online account API URL.");
        }
        String normalized = baseUrl.strip();
        if (!normalized.endsWith("/")) {
            normalized += "/";
        }
        URI configured = URI.create(normalized);
        String scheme = configured.getScheme();
        String host = configured.getHost();
        if (host == null || !("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))
                || configured.getUserInfo() != null || configured.getQuery() != null
                || configured.getFragment() != null) {
            throw new IllegalArgumentException("The account API URL must be an HTTP(S) base URL.");
        }
        if ("http".equalsIgnoreCase(scheme) && !isLoopback(host)) {
            throw new IllegalArgumentException("Online account URLs must use HTTPS.");
        }
        baseUri = configured;
        http = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(4))
            .build();
    }

    public Session register(String username, String password) throws IOException, InterruptedException {
        return authenticate("v1/auth/register", username, password);
    }

    public Session login(String username, String password) throws IOException, InterruptedException {
        return authenticate("v1/auth/login", username, password);
    }

    public void logout(Session session) throws IOException, InterruptedException {
        request("POST", "v1/auth/logout", session, new byte[0], "text/plain");
    }

    public Session rename(Session session, String username) throws IOException, InterruptedException {
        HttpResponse<byte[]> response = request("POST", "v1/account/rename", session,
            form("username", username), "application/x-www-form-urlencoded; charset=utf-8");
        String accountId = requiredHeader(response, "X-Account-ID");
        String updatedUsername = requiredHeader(response, "X-Account-Username");
        validateIdentity(accountId, updatedUsername, session.token());
        return new Session(accountId, updatedUsername, session.token());
    }

    public void changePassword(Session session, String password)
            throws IOException, InterruptedException {
        request("POST", "v1/account/password", session, form("password", password),
            "application/x-www-form-urlencoded; charset=utf-8");
    }

    public void deleteAccount(Session session) throws IOException, InterruptedException {
        request("DELETE", "v1/account", session, new byte[0], "text/plain");
    }

    public Optional<byte[]> downloadProgress(Session session) throws IOException, InterruptedException {
        HttpResponse<byte[]> response = requestAllowingNotFound(
            "GET", "v1/progress", session, new byte[0], "application/octet-stream");
        if (response.statusCode() == 404) {
            return Optional.empty();
        }
        requireSuccess(response);
        if (response.body().length > MAX_PROGRESS_BYTES) {
            throw new IOException("Cloud progress is larger than the allowed limit.");
        }
        return Optional.of(response.body());
    }

    public void uploadProgress(Session session, byte[] progress) throws IOException, InterruptedException {
        if (progress.length == 0 || progress.length > MAX_PROGRESS_BYTES) {
            throw new IOException("Progress must be between 1 byte and 64 KB.");
        }
        request("PUT", "v1/progress", session, progress, "application/octet-stream");
    }

    public void syncProgress(Session session, Path localProgress)
            throws IOException, InterruptedException {
        Optional<byte[]> cloud = downloadProgress(session);
        byte[] local = Files.isRegularFile(localProgress) ? Files.readAllBytes(localProgress) : null;
        byte[] merged = mergeProgress(local, cloud.orElse(null));
        if (merged == null) {
            return;
        }
        writeAtomically(localProgress, merged);
        uploadProgress(session, merged);
    }

    private Session authenticate(String endpoint, String username, String password)
            throws IOException, InterruptedException {
        HttpResponse<byte[]> response = request("POST", endpoint, null,
            form("username", username, "password", password),
            "application/x-www-form-urlencoded; charset=utf-8");
        requireSuccess(response);
        String accountId = requiredHeader(response, "X-Account-ID");
        String accountUsername = requiredHeader(response, "X-Account-Username");
        String token = requiredHeader(response, "X-Session-Token");
        validateIdentity(accountId, accountUsername, token);
        return new Session(accountId, accountUsername, token);
    }

    private HttpResponse<byte[]> request(String method, String path, Session session, byte[] body,
                                         String contentType)
            throws IOException, InterruptedException {
        HttpResponse<byte[]> response = requestAllowingNotFound(method, path, session, body, contentType);
        requireSuccess(response);
        return response;
    }

    private HttpResponse<byte[]> requestAllowingNotFound(String method, String path, Session session,
                                                         byte[] body, String contentType)
            throws IOException, InterruptedException {
        HttpRequest.Builder builder = HttpRequest.newBuilder(baseUri.resolve(path))
            .timeout(Duration.ofSeconds(8))
            .header("Accept", "application/octet-stream, text/plain")
            .header("Content-Type", contentType);
        if (session != null) {
            builder.header("Authorization", "Bearer " + session.token());
        }
        HttpRequest.BodyPublisher publisher = body.length == 0
            ? HttpRequest.BodyPublishers.noBody()
            : HttpRequest.BodyPublishers.ofByteArray(body);
        HttpRequest request = builder.method(method, publisher).build();
        return http.send(request, HttpResponse.BodyHandlers.ofByteArray());
    }

    private static void requireSuccess(HttpResponse<byte[]> response) throws IOException {
        if (response.statusCode() < 200 || response.statusCode() >= 300) {
            String message = new String(response.body(), StandardCharsets.UTF_8).strip();
            if (message.isEmpty()) {
                message = "The account service returned HTTP " + response.statusCode() + ".";
            }
            throw new IOException(message);
        }
    }

    private static String requiredHeader(HttpResponse<?> response, String name) throws IOException {
        return response.headers().firstValue(name)
            .orElseThrow(() -> new IOException("The account service omitted " + name + "."));
    }

    private static void validateIdentity(String accountId, String username, String token)
            throws IOException {
        if (!ACCOUNT_ID.matcher(accountId).matches() || !USERNAME.matcher(username).matches()
                || !SESSION_TOKEN.matcher(token).matches()) {
            throw new IOException("The account service returned invalid account credentials.");
        }
    }

    private static byte[] form(String... values) {
        StringBuilder encoded = new StringBuilder();
        for (int i = 0; i < values.length; i += 2) {
            if (!encoded.isEmpty()) {
                encoded.append('&');
            }
            encoded.append(URLEncoder.encode(values[i], StandardCharsets.UTF_8));
            encoded.append('=');
            encoded.append(URLEncoder.encode(values[i + 1], StandardCharsets.UTF_8));
        }
        return encoded.toString().getBytes(StandardCharsets.UTF_8);
    }

    private static byte[] mergeProgress(byte[] local, byte[] cloud) throws IOException {
        if (local == null || local.length == 0) {
            if (cloud == null || cloud.length == 0) {
                return null;
            }
            loadProperties(cloud);
            return cloud;
        }
        if (cloud == null || cloud.length == 0) {
            loadProperties(local);
            return local;
        }
        Properties localProperties = loadProperties(local);
        Properties cloudProperties = loadProperties(cloud);
        Properties merged = new Properties();
        merged.putAll(cloudProperties);
        localProperties.forEach(merged::putIfAbsent);

        for (GameDefinition game : GameCatalog.all()) {
            String id = game.id();
            for (int level = 1; level <= 5; level++) {
                String bestKey = id + ".best." + level;
                merged.setProperty(bestKey, Integer.toString(Math.max(
                    propertyInt(localProperties, bestKey), propertyInt(cloudProperties, bestKey))));
                String completedKey = id + ".completed." + level;
                if (Boolean.parseBoolean(localProperties.getProperty(completedKey, "false"))
                        || Boolean.parseBoolean(cloudProperties.getProperty(completedKey, "false"))) {
                    merged.setProperty(completedKey, "true");
                }
            }
            String unlockedKey = id + ".unlocked";
            int unlocked = Math.max(propertyInt(localProperties, unlockedKey, 1),
                propertyInt(cloudProperties, unlockedKey, 1));
            merged.setProperty(unlockedKey, Integer.toString(Math.max(1, Math.min(5, unlocked))));
            String attemptsKey = id + ".attempts";
            merged.setProperty(attemptsKey, Integer.toString(Math.max(
                propertyInt(localProperties, attemptsKey),
                propertyInt(cloudProperties, attemptsKey))));
            String deviceAttemptsPrefix = attemptsKey + ".";
            Set<String> deviceAttemptKeys = new HashSet<>();
            localProperties.stringPropertyNames().stream()
                .filter(key -> key.startsWith(deviceAttemptsPrefix))
                .forEach(deviceAttemptKeys::add);
            cloudProperties.stringPropertyNames().stream()
                .filter(key -> key.startsWith(deviceAttemptsPrefix))
                .forEach(deviceAttemptKeys::add);
            for (String key : deviceAttemptKeys) {
                merged.setProperty(key, Long.toString(Math.max(
                    propertyLong(localProperties, key), propertyLong(cloudProperties, key))));
            }
        }
        if (localProperties.containsKey("difficulty")) {
            merged.setProperty("difficulty", localProperties.getProperty("difficulty"));
        }
        return storeProperties(merged);
    }

    private static Properties loadProperties(byte[] data) throws IOException {
        Properties properties = new Properties();
        try {
            properties.load(new ByteArrayInputStream(data));
        } catch (IllegalArgumentException error) {
            throw new IOException("Saved progress is malformed.", error);
        }
        return properties;
    }

    private static byte[] storeProperties(Properties properties) throws IOException {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        properties.store(output, "IT ARCADE player progress");
        return output.toByteArray();
    }

    private static int propertyInt(Properties properties, String key) {
        return propertyInt(properties, key, 0);
    }

    private static int propertyInt(Properties properties, String key, int fallback) {
        try {
            return Integer.parseInt(properties.getProperty(key, Integer.toString(fallback)));
        } catch (NumberFormatException error) {
            return fallback;
        }
    }

    private static long propertyLong(Properties properties, String key) {
        try {
            return Long.parseLong(properties.getProperty(key, "0"));
        } catch (NumberFormatException error) {
            return 0;
        }
    }

    private static void writeAtomically(Path target, byte[] bytes) throws IOException {
        Files.createDirectories(target.getParent());
        Path temporary = Files.createTempFile(target.getParent(), "progress-", ".tmp");
        try {
            Files.write(temporary, bytes);
            try {
                Files.move(temporary, target, StandardCopyOption.REPLACE_EXISTING,
                    StandardCopyOption.ATOMIC_MOVE);
            } catch (AtomicMoveNotSupportedException error) {
                Files.move(temporary, target, StandardCopyOption.REPLACE_EXISTING);
            }
        } finally {
            Files.deleteIfExists(temporary);
        }
    }

    private static boolean isLoopback(String host) {
        return "localhost".equalsIgnoreCase(host) || "127.0.0.1".equals(host)
            || "::1".equals(host) || "[::1]".equalsIgnoreCase(host);
    }

    public record Session(String accountId, String username, String token) {}
}

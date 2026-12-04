import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.InetSocketAddress;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Pattern;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

public final class OnlineAccountServer implements AutoCloseable {
    private static final int PASSWORD_ITERATIONS = 310_000;
    private static final int MAX_FORM_BYTES = 4_096;
    private static final int MAX_PROGRESS_BYTES = 65_536;
    private static final long SESSION_LIFETIME_MILLIS = 30L * 24 * 60 * 60 * 1000;
    private static final Pattern USERNAME_PATTERN = Pattern.compile("[A-Za-z0-9_-]{3,16}");
    private static final Pattern ACCOUNT_ID_PATTERN =
        Pattern.compile("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}");

    private final Path dataDirectory;
    private final Path accountsFile;
    private final Map<String, Account> accounts = new LinkedHashMap<>();
    private final Map<String, Session> sessions = new ConcurrentHashMap<>();
    private final Map<String, ArrayDeque<Long>> loginAttempts = new HashMap<>();
    private final SecureRandom random = new SecureRandom();
    private final HttpServer server;
    private final ExecutorService executor = Executors.newCachedThreadPool();

    public OnlineAccountServer(int port, Path dataDirectory) throws IOException {
        this(new InetSocketAddress("127.0.0.1", port), dataDirectory);
    }

    public OnlineAccountServer(InetSocketAddress address, Path dataDirectory) throws IOException {
        this.dataDirectory = dataDirectory.toAbsolutePath().normalize();
        Files.createDirectories(this.dataDirectory);
        accountsFile = this.dataDirectory.resolve("accounts.properties");
        loadAccounts();
        server = HttpServer.create(address, 0);
        server.setExecutor(executor);
        server.createContext("/", this::handle);
    }

    public void start() {
        server.start();
    }

    public int port() {
        return server.getAddress().getPort();
    }

    @Override
    public void close() {
        server.stop(0);
        executor.shutdownNow();
        sessions.clear();
    }

    public static void main(String[] args) throws Exception {
        String host = System.getenv().getOrDefault("IT_ARCADE_HOST", "127.0.0.1");
        String portValue = System.getenv().getOrDefault("PORT", "8080");
        String configuredData = System.getenv().getOrDefault(
            "IT_ARCADE_SERVER_DATA", "backend-data");
        int port = Integer.parseInt(portValue);
        OnlineAccountServer application = new OnlineAccountServer(
            new InetSocketAddress(host, port), Path.of(configuredData));
        Runtime.getRuntime().addShutdownHook(new Thread(application::close));
        application.start();
        System.out.printf("IT ARCADE account API listening on %s:%d%n", host, application.port());
        new CountDownLatch(1).await();
    }

    private void handle(HttpExchange exchange) {
        try {
            dispatch(exchange);
        } catch (ApiException error) {
            respondSafely(exchange, error.status, error.getMessage());
        } catch (GeneralSecurityException error) {
            System.err.println("[account-api] Password hashing failed: " + error.getMessage());
            respondSafely(exchange, 500, "The account service could not complete the request.");
        } catch (IOException error) {
            System.err.println("[account-api] Request failed: " + error.getMessage());
            respondSafely(exchange, 500, "The account service could not complete the request.");
        } finally {
            exchange.close();
        }
    }

    private void dispatch(HttpExchange exchange) throws IOException, GeneralSecurityException, ApiException {
        String method = exchange.getRequestMethod();
        String path = exchange.getRequestURI().getPath();

        if ("GET".equals(method) && "/health".equals(path)) {
            respond(exchange, 200, "text/plain; charset=utf-8", "OK".getBytes(StandardCharsets.UTF_8));
            return;
        }
        if ("POST".equals(method) && "/v1/auth/register".equals(path)) {
            Map<String, String> form = readForm(exchange);
            checkLoginRate(exchange);
            recordLoginFailure(exchange);
            Account account = register(form.get("username"), form.get("password"));
            clearLoginFailures(exchange);
            issueSession(exchange, account, 201);
            return;
        }
        if ("POST".equals(method) && "/v1/auth/login".equals(path)) {
            Map<String, String> form = readForm(exchange);
            checkLoginRate(exchange);
            Account account = authenticate(form.get("username"), form.get("password"));
            if (account == null) {
                recordLoginFailure(exchange);
                throw new ApiException(401, "Username or password is incorrect.");
            }
            clearLoginFailures(exchange);
            issueSession(exchange, account, 200);
            return;
        }
        if ("POST".equals(method) && "/v1/auth/logout".equals(path)) {
            String token = bearerToken(exchange);
            requireAccount(exchange);
            sessions.remove(token);
            respond(exchange, 204, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        if ("GET".equals(method) && "/v1/account".equals(path)) {
            Account account = requireAccount(exchange);
            addAccountHeaders(exchange, account);
            respond(exchange, 200, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        if ("POST".equals(method) && "/v1/account/rename".equals(path)) {
            Account current = requireAccount(exchange);
            String username = readForm(exchange).get("username");
            Account renamed = rename(current, username);
            addAccountHeaders(exchange, renamed);
            respond(exchange, 200, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        if ("POST".equals(method) && "/v1/account/password".equals(path)) {
            Account current = requireAccount(exchange);
            String password = readForm(exchange).get("password");
            changePassword(current, password, bearerToken(exchange));
            respond(exchange, 204, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        if ("DELETE".equals(method) && "/v1/account".equals(path)) {
            Account current = requireAccount(exchange);
            deleteAccount(current);
            respond(exchange, 204, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        if ("GET".equals(method) && "/v1/progress".equals(path)) {
            Account account = requireAccount(exchange);
            Path progressFile = progressFile(account.id);
            if (!Files.isRegularFile(progressFile)) {
                throw new ApiException(404, "No cloud progress has been saved yet.");
            }
            byte[] progress = Files.readAllBytes(progressFile);
            if (progress.length > MAX_PROGRESS_BYTES) {
                throw new ApiException(500, "Stored progress is larger than the allowed limit.");
            }
            respond(exchange, 200, "application/octet-stream", progress);
            return;
        }
        if ("PUT".equals(method) && "/v1/progress".equals(path)) {
            Account account = requireAccount(exchange);
            byte[] progress = readBody(exchange, MAX_PROGRESS_BYTES);
            validateProgress(progress);
            writeAtomically(progressFile(account.id), progress);
            respond(exchange, 204, "text/plain; charset=utf-8", new byte[0]);
            return;
        }
        throw new ApiException(404, "The requested account API route was not found.");
    }

    private synchronized Account register(String rawUsername, String password)
            throws IOException, GeneralSecurityException, ApiException {
        String username = validateUsername(rawUsername);
        validatePassword(password);
        if (accounts.values().stream().anyMatch(account ->
                account.username.equalsIgnoreCase(username))) {
            throw new ApiException(409, "That username is already registered.");
        }
        byte[] salt = new byte[16];
        random.nextBytes(salt);
        String id = UUID.randomUUID().toString();
        Account account = new Account(id, username, encode(salt), encode(hash(password, salt)));
        accounts.put(id, account);
        try {
            saveAccounts();
        } catch (IOException error) {
            accounts.remove(id);
            throw error;
        }
        return account;
    }

    private Account authenticate(String rawUsername, String password) throws GeneralSecurityException {
        String username = rawUsername == null ? "" : rawUsername.strip();
        String safePassword = password == null ? "" : password;
        if (safePassword.length() > 128) {
            return null;
        }
        Account found;
        synchronized (this) {
            found = accounts.values().stream()
                .filter(account -> account.username.equalsIgnoreCase(username))
                .findFirst().orElse(null);
        }
        if (found == null) {
            byte[] dummySalt = new byte[16];
            hash(safePassword, dummySalt);
            return null;
        }
        byte[] expected = decode(found.passwordHash);
        byte[] actual = hash(safePassword, decode(found.salt));
        return MessageDigest.isEqual(expected, actual) ? found : null;
    }

    private synchronized Account rename(Account current, String rawUsername)
            throws IOException, ApiException {
        String username = validateUsername(rawUsername);
        if (accounts.values().stream().anyMatch(account ->
                !account.id.equals(current.id) && account.username.equalsIgnoreCase(username))) {
            throw new ApiException(409, "That username is already registered.");
        }
        Account renamed = new Account(current.id, username, current.salt, current.passwordHash);
        accounts.put(current.id, renamed);
        try {
            saveAccounts();
        } catch (IOException error) {
            accounts.put(current.id, current);
            throw error;
        }
        return renamed;
    }

    private synchronized void changePassword(Account current, String password, String currentToken)
            throws IOException, GeneralSecurityException, ApiException {
        validatePassword(password);
        byte[] salt = new byte[16];
        random.nextBytes(salt);
        Account changed = new Account(current.id, current.username, encode(salt),
            encode(hash(password, salt)));
        accounts.put(current.id, changed);
        try {
            saveAccounts();
        } catch (IOException error) {
            accounts.put(current.id, current);
            throw error;
        }
        sessions.entrySet().removeIf(entry -> entry.getValue().accountId.equals(current.id)
            && !entry.getKey().equals(currentToken));
    }

    private synchronized void deleteAccount(Account current) throws IOException {
        Account removed = accounts.remove(current.id);
        try {
            saveAccounts();
        } catch (IOException error) {
            if (removed != null) {
                accounts.put(current.id, removed);
            }
            throw error;
        }
        sessions.entrySet().removeIf(entry -> entry.getValue().accountId.equals(current.id));
        Files.deleteIfExists(progressFile(current.id));
    }

    private void issueSession(HttpExchange exchange, Account account, int status) {
        byte[] tokenBytes = new byte[32];
        random.nextBytes(tokenBytes);
        String token = Base64.getUrlEncoder().withoutPadding().encodeToString(tokenBytes);
        sessions.put(token, new Session(account.id, System.currentTimeMillis() + SESSION_LIFETIME_MILLIS));
        addAccountHeaders(exchange, account);
        exchange.getResponseHeaders().set("X-Session-Token", token);
        respondUnchecked(exchange, status, "text/plain; charset=utf-8", new byte[0]);
    }

    private Account requireAccount(HttpExchange exchange) throws ApiException {
        String token = bearerToken(exchange);
        Session session = sessions.get(token);
        if (session == null || session.expiresAt < System.currentTimeMillis()) {
            sessions.remove(token);
            throw new ApiException(401, "Your session has expired. Sign in again.");
        }
        synchronized (this) {
            Account account = accounts.get(session.accountId);
            if (account == null) {
                sessions.remove(token);
                throw new ApiException(401, "Your session is no longer valid. Sign in again.");
            }
            return account;
        }
    }

    private String bearerToken(HttpExchange exchange) throws ApiException {
        String authorization = exchange.getRequestHeaders().getFirst("Authorization");
        if (authorization == null || !authorization.startsWith("Bearer ")) {
            throw new ApiException(401, "Sign in to continue.");
        }
        return authorization.substring("Bearer ".length()).strip();
    }

    private void checkLoginRate(HttpExchange exchange) throws ApiException {
        String address = clientAddress(exchange);
        long now = System.currentTimeMillis();
        synchronized (loginAttempts) {
            ArrayDeque<Long> attempts = loginAttempts.computeIfAbsent(address, ignored -> new ArrayDeque<>());
            while (!attempts.isEmpty() && now - attempts.peekFirst() > 60_000) {
                attempts.removeFirst();
            }
            if (attempts.size() >= 10) {
                throw new ApiException(429, "Too many sign-in attempts. Try again in a minute.");
            }
        }
    }

    private void recordLoginFailure(HttpExchange exchange) {
        synchronized (loginAttempts) {
            loginAttempts.computeIfAbsent(clientAddress(exchange), ignored -> new ArrayDeque<>())
                .addLast(System.currentTimeMillis());
        }
    }

    private void clearLoginFailures(HttpExchange exchange) {
        synchronized (loginAttempts) {
            loginAttempts.remove(clientAddress(exchange));
        }
    }

    private String clientAddress(HttpExchange exchange) {
        return exchange.getRemoteAddress().getAddress().getHostAddress();
    }

    private Map<String, String> readForm(HttpExchange exchange) throws IOException, ApiException {
        byte[] body = readBody(exchange, MAX_FORM_BYTES);
        Map<String, String> form = new HashMap<>();
        String encoded = new String(body, StandardCharsets.UTF_8);
        if (encoded.isEmpty()) {
            return form;
        }
        try {
            for (String pair : encoded.split("&")) {
                int separator = pair.indexOf('=');
                String key = URLDecoder.decode(separator < 0 ? pair : pair.substring(0, separator),
                    StandardCharsets.UTF_8);
                String value = URLDecoder.decode(separator < 0 ? "" : pair.substring(separator + 1),
                    StandardCharsets.UTF_8);
                form.put(key, value);
            }
            return form;
        } catch (IllegalArgumentException error) {
            throw new ApiException(400, "The form data is invalid.");
        }
    }

    private byte[] readBody(HttpExchange exchange, int limit) throws IOException, ApiException {
        String contentLength = exchange.getRequestHeaders().getFirst("Content-Length");
        if (contentLength != null) {
            try {
                if (Long.parseLong(contentLength) > limit) {
                    throw new ApiException(413, "The request is too large.");
                }
            } catch (NumberFormatException error) {
                throw new ApiException(400, "The request length is invalid.");
            }
        }
        try (InputStream input = exchange.getRequestBody();
             ByteArrayOutputStream output = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int total = 0;
            int count;
            while ((count = input.read(buffer)) != -1) {
                total += count;
                if (total > limit) {
                    throw new ApiException(413, "The request is too large.");
                }
                output.write(buffer, 0, count);
            }
            return output.toByteArray();
        }
    }

    private void validateProgress(byte[] bytes) throws ApiException {
        if (bytes.length == 0) {
            throw new ApiException(400, "Progress data cannot be empty.");
        }
        Properties properties = new Properties();
        try {
            properties.load(new ByteArrayInputStream(bytes));
        } catch (IllegalArgumentException | IOException error) {
            throw new ApiException(400, "The progress data is invalid.");
        }
        if (properties.size() > 512) {
            throw new ApiException(400, "The progress data contains too many fields.");
        }
    }

    private synchronized void loadAccounts() throws IOException {
        if (!Files.isRegularFile(accountsFile)) {
            return;
        }
        Properties properties = new Properties();
        try (InputStream input = Files.newInputStream(accountsFile)) {
            properties.load(input);
        }
        for (String id : properties.getProperty("account.ids", "").split(",")) {
            if (id.isBlank()) {
                continue;
            }
            if (!ACCOUNT_ID_PATTERN.matcher(id).matches()) {
                throw new IOException("Invalid account identifier in " + accountsFile + ".");
            }
            String prefix = "account." + id + ".";
            String username = properties.getProperty(prefix + "username", "");
            String salt = properties.getProperty(prefix + "salt", "");
            String hash = properties.getProperty(prefix + "passwordHash", "");
            if (!USERNAME_PATTERN.matcher(username).matches()) {
                throw new IOException("Invalid username in " + accountsFile + ".");
            }
            try {
                if (Base64.getDecoder().decode(salt).length != 16
                        || Base64.getDecoder().decode(hash).length != 32) {
                    throw new IOException("Invalid password hash in " + accountsFile + ".");
                }
            } catch (IllegalArgumentException error) {
                throw new IOException("Invalid password hash in " + accountsFile + ".", error);
            }
            accounts.put(id, new Account(id, username, salt, hash));
        }
    }

    private synchronized void saveAccounts() throws IOException {
        Properties properties = new Properties();
        List<String> ids = new ArrayList<>(accounts.keySet());
        ids.sort(Comparator.naturalOrder());
        properties.setProperty("account.ids", String.join(",", ids));
        for (Account account : accounts.values()) {
            String prefix = "account." + account.id + ".";
            properties.setProperty(prefix + "username", account.username);
            properties.setProperty(prefix + "salt", account.salt);
            properties.setProperty(prefix + "passwordHash", account.passwordHash);
        }
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        properties.store(output, "IT ARCADE online accounts");
        writeAtomically(accountsFile, output.toByteArray());
    }

    private Path progressFile(String accountId) {
        if (!ACCOUNT_ID_PATTERN.matcher(accountId).matches()) {
            throw new IllegalArgumentException("Invalid account identifier.");
        }
        return dataDirectory.resolve(accountId + ".progress");
    }

    private static void writeAtomically(Path target, byte[] bytes) throws IOException {
        Path temporary = Files.createTempFile(target.getParent(), "account-", ".tmp");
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

    private static String validateUsername(String rawUsername) throws ApiException {
        String username = rawUsername == null ? "" : rawUsername.strip();
        if (!USERNAME_PATTERN.matcher(username).matches()) {
            throw new ApiException(400, "Username must be 3-16 letters, numbers, underscores, or hyphens.");
        }
        return username;
    }

    private static void validatePassword(String password) throws ApiException {
        if (password == null || password.length() < 8 || password.length() > 128) {
            throw new ApiException(400, "Password must be 8-128 characters.");
        }
    }

    private static byte[] hash(String password, byte[] salt) throws GeneralSecurityException {
        PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, PASSWORD_ITERATIONS, 256);
        try {
            return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                .generateSecret(spec).getEncoded();
        } finally {
            spec.clearPassword();
        }
    }

    private static String encode(byte[] bytes) {
        return Base64.getEncoder().encodeToString(bytes);
    }

    private static byte[] decode(String value) {
        return Base64.getDecoder().decode(value);
    }

    private static void addAccountHeaders(HttpExchange exchange, Account account) {
        exchange.getResponseHeaders().set("X-Account-ID", account.id);
        exchange.getResponseHeaders().set("X-Account-Username", account.username);
    }

    private void respondSafely(HttpExchange exchange, int status, String message) {
        try {
            respond(exchange, status, "text/plain; charset=utf-8",
                message.getBytes(StandardCharsets.UTF_8));
        } catch (IOException error) {
            System.err.println("[account-api] Could not send response: " + error.getMessage());
        }
    }

    private void respondUnchecked(HttpExchange exchange, int status, String contentType, byte[] body) {
        try {
            respond(exchange, status, contentType, body);
        } catch (IOException error) {
            System.err.println("[account-api] Could not send response: " + error.getMessage());
        }
    }

    private void respond(HttpExchange exchange, int status, String contentType, byte[] body)
            throws IOException {
        exchange.getResponseHeaders().set("Cache-Control", "no-store");
        exchange.getResponseHeaders().set("X-Content-Type-Options", "nosniff");
        exchange.getResponseHeaders().set("Content-Type", contentType);
        if (body.length == 0) {
            exchange.sendResponseHeaders(status, -1);
        } else {
            exchange.sendResponseHeaders(status, body.length);
            exchange.getResponseBody().write(body);
        }
    }

    private record Account(String id, String username, String salt, String passwordHash) {}

    private record Session(String accountId, long expiresAt) {}

    private static final class ApiException extends Exception {
        private final int status;

        private ApiException(int status, String message) {
            super(message);
            this.status = status;
        }
    }
}

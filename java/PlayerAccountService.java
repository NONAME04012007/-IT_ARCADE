import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.AtomicMoveNotSupportedException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.security.GeneralSecurityException;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Properties;
import java.util.UUID;
import java.util.regex.Pattern;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;

public final class PlayerAccountService {
    private PlayerAccountService() {}

    public static void main(String[] args) {
        if (args.length != 1) {
            System.err.println("Expected the arcade data directory.");
            System.exit(2);
        }
        try {
            AccountRepository repository = new AccountRepository(Paths.get(args[0]));
            AccountManager accounts = new AccountManager(repository);
            BufferedReader input = new BufferedReader(
                new InputStreamReader(System.in, StandardCharsets.UTF_8)
            );
            String request = input.readLine();
            if (request == null) {
                throw new IllegalArgumentException("No account operation was provided.");
            }
            dispatch(accounts, request);
        } catch (Exception error) {
            replyError(error.getMessage());
        }
    }

    public static final class AccountService {
        private final AccountManager accounts;

        public AccountService(Path dataDirectory) throws IOException {
            AccountRepository repository = new AccountRepository(dataDirectory);
            accounts = new AccountManager(repository);
        }

        public String activeId() {
            return accounts.activeId();
        }

        public List<AccountInfo> list() {
            List<AccountInfo> result = new ArrayList<>();
            for (PlayerAccount account : accounts.list()) {
                result.add(new AccountInfo(account.id(), account.username(),
                    Objects.equals(account.id(), accounts.activeId())));
            }
            return List.copyOf(result);
        }

        public String register(String username, String password)
                throws GeneralSecurityException, IOException {
            return accounts.register(username, password);
        }

        public String authenticate(String username, String password) throws GeneralSecurityException {
            return accounts.authenticate(username, password);
        }

        public String login(String username, String password) throws GeneralSecurityException, IOException {
            return accounts.login(username, password);
        }

        public void logout() throws IOException {
            accounts.logout();
        }

        public void update(String accountId, String username, String password)
                throws GeneralSecurityException, IOException {
            accounts.update(accountId, username, password);
        }

        public void delete(String accountId) throws IOException {
            accounts.delete(accountId);
        }
    }

    public record AccountInfo(String id, String username, boolean active) {}

    private static void dispatch(AccountManager accounts, String request) throws Exception {
        String[] parts = request.split("\\t", -1);
        String action = parts[0];
        List<String> values = new ArrayList<>();
        for (int i = 1; i < parts.length; i++) {
            values.add(decode(parts[i]));
        }

        switch (action) {
            case "list":
                System.out.println("OK\t" + (accounts.activeId() == null ? "" : accounts.activeId()));
                for (PlayerAccount account : accounts.list()) {
                    System.out.println("ACCOUNT\t" + account.id() + "\t" + account.username()
                        + "\t" + account.id().equals(accounts.activeId()));
                }
                break;
            case "register":
                System.out.println("OK\t" + accounts.register(value(values, 0), value(values, 1)));
                break;
            case "authenticate":
                String accountId = accounts.authenticate(value(values, 0), value(values, 1));
                System.out.println(accountId == null ? "NONE" : "OK\t" + accountId);
                break;
            case "login":
                String loginId = accounts.login(value(values, 0), value(values, 1));
                System.out.println(loginId == null ? "NONE" : "OK\t" + loginId);
                break;
            case "logout":
                accounts.logout();
                System.out.println("OK");
                break;
            case "rename":
                accounts.rename(value(values, 0), value(values, 1));
                System.out.println("OK");
                break;
            case "update":
                accounts.update(value(values, 0), value(values, 1), value(values, 2));
                System.out.println("OK");
                break;
            case "password":
                accounts.changePassword(value(values, 0), value(values, 1));
                System.out.println("OK");
                break;
            case "delete":
                accounts.delete(value(values, 0));
                System.out.println("OK");
                break;
            default:
                throw new IllegalArgumentException("Unknown account operation.");
        }
    }

    private static String value(List<String> values, int index) {
        if (index >= values.size()) {
            throw new IllegalArgumentException("An account operation is missing a value.");
        }
        return values.get(index);
    }

    private static String decode(String value) {
        return new String(Base64.getDecoder().decode(value), StandardCharsets.UTF_8);
    }

    private static String encode(String value) {
        return Base64.getEncoder().encodeToString(
            (value == null ? "Account operation failed." : value).getBytes(StandardCharsets.UTF_8)
        );
    }

    private static void replyError(String message) {
        System.out.println("ERROR\t" + encode(message));
    }

    private abstract static class PlayerAccount {
        private final String id;
        private final String username;
        private final String salt;
        private final String passwordHash;
        private final boolean legacy;

        private PlayerAccount(String id, String username, String salt, String passwordHash, boolean legacy) {
            this.id = id;
            this.username = username;
            this.salt = salt;
            this.passwordHash = passwordHash;
            this.legacy = legacy;
        }

        String id() {
            return id;
        }

        String username() {
            return username;
        }

        String salt() {
            return salt;
        }

        String passwordHash() {
            return passwordHash;
        }

        abstract boolean verifyPassword(String password) throws GeneralSecurityException;
        abstract PlayerAccount renamed(String newUsername);
        abstract PlayerAccount withPassword(String password) throws GeneralSecurityException;

        private static PlayerAccount legacy(String id, String username) {
            return new LegacyPlayerAccount(id, username);
        }

        private static PlayerAccount create(String id, String username, String password)
                throws GeneralSecurityException {
            byte[] salt = new byte[16];
            new SecureRandom().nextBytes(salt);
            return new RegisteredPlayerAccount(id, username, toHex(salt), toHex(hash(password, salt)));
        }

        private static PlayerAccount restore(String id, String username, String salt,
                                             String passwordHash, boolean legacy) {
            return legacy
                ? new LegacyPlayerAccount(id, username)
                : new RegisteredPlayerAccount(id, username, salt, passwordHash);
        }

        private static byte[] hash(String password, byte[] salt) throws GeneralSecurityException {
            PBEKeySpec spec = new PBEKeySpec(password.toCharArray(), salt, 200_000, 256);
            try {
                return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                    .generateSecret(spec).getEncoded();
            } finally {
                spec.clearPassword();
            }
        }

        private static String toHex(byte[] bytes) {
            StringBuilder result = new StringBuilder(bytes.length * 2);
            for (byte value : bytes) {
                result.append(String.format("%02x", value & 0xff));
            }
            return result.toString();
        }

        private static byte[] fromHex(String value) {
            if (value.length() % 2 != 0) {
                throw new IllegalArgumentException("Invalid stored account credentials.");
            }
            byte[] bytes = new byte[value.length() / 2];
            for (int i = 0; i < value.length(); i += 2) {
                bytes[i / 2] = (byte) Integer.parseInt(value.substring(i, i + 2), 16);
            }
            return bytes;
        }
    }

    private static final class LegacyPlayerAccount extends PlayerAccount {
        private LegacyPlayerAccount(String id, String username) {
            super(id, username, "", "", true);
        }

        @Override
        boolean verifyPassword(String password) {
            return password.isEmpty();
        }

        @Override
        PlayerAccount renamed(String newUsername) {
            return new LegacyPlayerAccount(id(), newUsername);
        }

        @Override
        PlayerAccount withPassword(String password) throws GeneralSecurityException {
            return PlayerAccount.create(id(), username(), password);
        }
    }

    private static final class RegisteredPlayerAccount extends PlayerAccount {
        private RegisteredPlayerAccount(String id, String username, String salt, String passwordHash) {
            super(id, username, salt, passwordHash, false);
        }

        @Override
        boolean verifyPassword(String password) throws GeneralSecurityException {
            if (passwordHash().isEmpty()) {
                return false;
            }
            byte[] expected = PlayerAccount.fromHex(passwordHash());
            byte[] actual = PlayerAccount.hash(password, PlayerAccount.fromHex(salt()));
            return MessageDigest.isEqual(expected, actual);
        }

        @Override
        PlayerAccount renamed(String newUsername) {
            return new RegisteredPlayerAccount(id(), newUsername, salt(), passwordHash());
        }

        @Override
        PlayerAccount withPassword(String password) throws GeneralSecurityException {
            return PlayerAccount.create(id(), username(), password);
        }
    }

    private static final class AccountRepository {
        private static final Pattern ID_PATTERN = Pattern.compile("[a-zA-Z0-9_-]{1,64}");
        private static final Pattern USERNAME_PATTERN = Pattern.compile("[A-Za-z0-9_-]{3,16}");
        private final Path file;
        private final Map<String, PlayerAccount> accounts = new LinkedHashMap<>();
        private String activeId;

        private AccountRepository(Path directory) throws IOException {
            Files.createDirectories(directory);
            file = directory.resolve("accounts.properties");
            if (Files.exists(file)) {
                load();
            } else {
                accounts.put("local-player", PlayerAccount.legacy("local-player", "PLAYER"));
                activeId = "local-player";
                save();
            }
            if (activeId != null && !accounts.containsKey(activeId)) {
                activeId = null;
                save();
            }
        }

        private void load() throws IOException {
            Properties properties = new Properties();
            try (var stream = Files.newInputStream(file)) {
                properties.load(stream);
            }
            String ids = properties.getProperty("account.ids", "");
            for (String id : ids.split(",")) {
                if (!ID_PATTERN.matcher(id).matches()) {
                    continue;
                }
                String prefix = "account." + id + ".";
                String username = properties.getProperty(prefix + "username", "");
                if (!USERNAME_PATTERN.matcher(username).matches()) {
                    continue;
                }
                accounts.put(id, PlayerAccount.restore(
                    id,
                    username,
                    properties.getProperty(prefix + "salt", ""),
                    properties.getProperty(prefix + "passwordHash", ""),
                    Boolean.parseBoolean(properties.getProperty(prefix + "legacy", "false"))
                ));
            }
            activeId = properties.getProperty("activeId");
            if (activeId != null && activeId.isEmpty()) {
                activeId = null;
            }
        }

        private List<PlayerAccount> list() {
            List<PlayerAccount> result = new ArrayList<>(accounts.values());
            result.sort(Comparator.comparing(account -> account.username().toLowerCase()));
            return result;
        }

        private PlayerAccount get(String id) {
            return accounts.get(id);
        }

        private String activeId() {
            return activeId;
        }

        private void setActiveId(String id) {
            activeId = id;
        }

        private void put(PlayerAccount account) {
            accounts.put(account.id(), account);
        }

        private PlayerAccount remove(String id) {
            return accounts.remove(id);
        }

        private boolean usernameExists(String username, String exceptId) {
            return accounts.values().stream().anyMatch(account ->
                !account.id().equals(exceptId) && account.username().equalsIgnoreCase(username)
            );
        }

        private void save() throws IOException {
            Properties properties = new Properties();
            List<String> ids = new ArrayList<>(accounts.keySet());
            ids.sort(String::compareTo);
            properties.setProperty("account.ids", String.join(",", ids));
            properties.setProperty("activeId", activeId == null ? "" : activeId);
            for (PlayerAccount account : accounts.values()) {
                String prefix = "account." + account.id() + ".";
                properties.setProperty(prefix + "username", account.username());
                properties.setProperty(prefix + "salt", account.salt);
                properties.setProperty(prefix + "passwordHash", account.passwordHash);
                properties.setProperty(prefix + "legacy", Boolean.toString(account.legacy));
            }
            Path temporary = Files.createTempFile(file.getParent(), "accounts-", ".tmp");
            try {
                try (var stream = Files.newOutputStream(temporary)) {
                    properties.store(stream, "IT ARCADE player accounts");
                }
                try {
                    Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING,
                        StandardCopyOption.ATOMIC_MOVE);
                } catch (AtomicMoveNotSupportedException error) {
                    Files.move(temporary, file, StandardCopyOption.REPLACE_EXISTING);
                }
            } finally {
                Files.deleteIfExists(temporary);
            }
        }
    }

    private static final class AccountManager {
        private static final Pattern USERNAME_PATTERN = Pattern.compile("[A-Za-z0-9_-]{3,16}");
        private final AccountRepository repository;

        private AccountManager(AccountRepository repository) {
            this.repository = repository;
        }

        private List<PlayerAccount> list() {
            return repository.list();
        }

        private String activeId() {
            return repository.activeId();
        }

        private String register(String username, String password)
                throws GeneralSecurityException, IOException {
            username = validateUsername(username);
            validatePassword(password);
            if (repository.usernameExists(username, null)) {
                throw new IllegalArgumentException("That username is already registered.");
            }
            String id = UUID.randomUUID().toString().replace("-", "");
            PlayerAccount account = PlayerAccount.create(id, username, password);
            repository.put(account);
            try {
                repository.save();
            } catch (IOException error) {
                repository.remove(id);
                throw error;
            }
            return id;
        }

        private String authenticate(String username, String password) throws GeneralSecurityException {
            PlayerAccount account = repository.list().stream()
                .filter(item -> item.username().equalsIgnoreCase(username.trim()))
                .findFirst().orElse(null);
            return account != null && account.verifyPassword(password) ? account.id() : null;
        }

        private String login(String username, String password) throws GeneralSecurityException, IOException {
            String id = authenticate(username, password);
            if (id == null) {
                return null;
            }
            String previous = repository.activeId();
            repository.setActiveId(id);
            try {
                repository.save();
            } catch (IOException error) {
                repository.setActiveId(previous);
                throw error;
            }
            return id;
        }

        private void logout() throws IOException {
            String previous = repository.activeId();
            repository.setActiveId(null);
            try {
                repository.save();
            } catch (IOException error) {
                repository.setActiveId(previous);
                throw error;
            }
        }

        private void rename(String id, String username)
                throws GeneralSecurityException, IOException {
            update(id, username, "");
        }

        private void changePassword(String id, String password)
                throws GeneralSecurityException, IOException {
            update(id, "", password);
        }

        private void update(String id, String username, String password)
                throws GeneralSecurityException, IOException {
            PlayerAccount account = requireActiveAccount(id);
            PlayerAccount updated = account;
            if (!username.isEmpty()) {
                username = validateUsername(username);
                if (repository.usernameExists(username, id)) {
                    throw new IllegalArgumentException("That username is already registered.");
                }
                updated = updated.renamed(username);
            }
            if (!password.isEmpty()) {
                validatePassword(password);
                updated = updated.withPassword(password);
            }
            repository.put(updated);
            saveOrRestore(id, account);
        }

        private void delete(String id) throws IOException {
            PlayerAccount account = requireActiveAccount(id);
            String previousActive = repository.activeId();
            repository.remove(id);
            if (id.equals(previousActive)) {
                repository.setActiveId(null);
            }
            try {
                repository.save();
            } catch (IOException error) {
                repository.put(account);
                repository.setActiveId(previousActive);
                throw error;
            }
        }

        private PlayerAccount requireAccount(String id) {
            PlayerAccount account = repository.get(id);
            if (account == null) {
                throw new IllegalArgumentException("That account does not exist.");
            }
            return account;
        }

        private PlayerAccount requireActiveAccount(String id) {
            PlayerAccount account = requireAccount(id);
            if (!id.equals(repository.activeId())) {
                throw new IllegalArgumentException("Sign in to that account before changing it.");
            }
            return account;
        }

        private void saveOrRestore(String id, PlayerAccount previous) throws IOException {
            try {
                repository.save();
            } catch (IOException error) {
                repository.put(previous);
                throw error;
            }
        }

        private static String validateUsername(String username) {
            String value = username == null ? "" : username.trim();
            if (!USERNAME_PATTERN.matcher(value).matches()) {
                throw new IllegalArgumentException(
                    "Use 3-16 letters, numbers, underscores, or hyphens."
                );
            }
            return value;
        }

        private static void validatePassword(String password) {
            if (password == null || password.length() < 4) {
                throw new IllegalArgumentException("Password must be at least 4 characters.");
            }
            if (password.length() > 128) {
                throw new IllegalArgumentException("Password must be 128 characters or fewer.");
            }
        }
    }
}

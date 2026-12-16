"""Structural checks complement the executable storage and simulator tests."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[3]


def source(path):
    return (ROOT / path).read_text()


class GhostgramLaunchTests(unittest.TestCase):
    def setUp(self):
        self.delegate = source("submodules/TelegramUI/Sources/AppDelegate.swift")

    def test_termination_preserves_assertions_but_never_calls_asserting_getter(self):
        log = source("submodules/TelegramCore/Sources/Utils/Log.swift")
        getter = log.split("public static var sharedIfInitialized: Logger?", 1)[1].split("}", 1)[0]
        self.assertIn("return sharedLogger", getter)
        self.assertIn("assertionFailure()", log.split("public static var shared: Logger", 1)[1])
        terminate = self.delegate.split("func applicationWillTerminate", 1)[1].split("\n    }", 1)[0]
        self.assertIn("guard let logger = Logger.sharedIfInitialized", terminate)
        self.assertIn("termination.before-logger", terminate)
        self.assertNotIn("Logger.shared.", terminate)
        self.assertIn("logger.log(", terminate)

    def test_storage_and_logger_before_account_manager(self):
        launch = self.delegate.split("didFinishLaunchingWithOptions", 1)[1].split("configurationForConnecting", 1)[0]
        sequence = ["GGLaunchStorage.resolve", "try storage.prepare", "Logger.setSharedLogger(",
                    "PasscodeEnvironment.shared.configure", "ggApplicationDidLaunch(",
                    "BuildConfig.deviceSpecificEncryptionParameters", "setupAccountManager("]
        positions = [launch.index(stage) for stage in sequence]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn('message: "Error 2"', launch)
        self.assertNotIn("try! PasscodeEnvironment", launch)
        self.assertIn("if !isUITest && !isPrivate", launch)
        self.assertIn("return self.failLaunch(.write)", launch)
        self.assertIn("configuration.sharedContainerIdentifier = self.sharedContainerIdentifier", self.delegate)

    def test_private_keychain_scope_includes_wallet_cleanup(self):
        code = source("submodules/PasscodeCore/Sources/Passcode.swift")
        self.assertIn('usePrivateContainer ? "ghostgram.private.v1"', code)
        self.assertIn("!configuration.usePrivateContainer || configuration.processRole == .mainApp", code)
        shared = code.split("public func sharedAccessGroup()", 1)[1].split("func biometricKeychainService", 1)[0]
        self.assertIn("try self.privateAccessGroupLocked()", shared)
        self.assertIn("return configuration.appGroupIdentifier", shared)
        for path in ["PasscodeCore/Sources/Passcode", "WalletContext/Sources/WalletSecurity", "WalletContext/Sources/WalletStorage"]:
            self.assertIn("PasscodeKeychainScope.service(", source("submodules/" + path + ".swift"))

    def test_independent_diagnostics_only_accept_static_events(self):
        code = source("Ghostgram/GGHooks/TelegramUI/GGLaunchDiagnostics.swift")
        self.assertIn("stage: StaticString", code)
        self.assertIn('category: "Startup"', code)
        self.assertNotIn("Logger.shared", code)
        self.assertNotIn("localizedDescription", code)

    def test_api_identity_matches_network_and_login(self):
        for consumer in ["NetworkInitializationArguments(", "UnauthorizedApplicationContext("]:
            call = self.delegate.split(consumer, 1)[1]
            self.assertTrue(call.lstrip().startswith("apiId: apiId,"))
            self.assertTrue(call.split("apiId: apiId,", 1)[1].lstrip().startswith("apiHash: apiHash,"))
        setup = source("Ghostgram/GGHooks/TelegramUI/GGTelegramAPISetup.swift")
        self.assertIn("kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly", setup)
        self.assertIn("field.isSecureTextEntry = true", setup)
        self.assertNotIn("UserDefaults", setup)
        auth = source("submodules/AuthorizationUI/Sources/AuthorizationSequenceController.swift")
        state = auth.split("private func updateState", 1)[1]
        self.assertLess(state.index("if self.apiId == 0"), state.index("self.phoneEntryController"))
        self.assertIn("self.setViewControllers([self.splashController()]", state)

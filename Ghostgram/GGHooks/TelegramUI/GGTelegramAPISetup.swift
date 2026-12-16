import Foundation
import Security
import UIKit

/// Local configuration is private to the re-signed app. Use a configured build
/// to provide the same API identity to extensions on provisioned installations.
struct GGTelegramAPISetup {
    let accessGroup: String

    private var query: [String: Any] {
        return [
            kSecClass as String: kSecClassGenericPassword,
            kSecAttrAccessGroup as String: self.accessGroup,
            kSecAttrService as String: "org.ghostgram.telegram-api.v1",
            kSecAttrAccount as String: "client"
        ]
    }

    enum Failure: Error {
        case keychain
    }

    func load() throws -> GGTelegramAPI? {
        var query = self.query
        query[kSecReturnData as String] = true
        var item: CFTypeRef?
        let status = SecItemCopyMatching(query as CFDictionary, &item)
        if status == errSecItemNotFound {
            return nil
        }
        guard status == errSecSuccess, let data = item as? Data, let result = GGTelegramAPI(data: data) else {
            throw Failure.keychain
        }
        return result
    }

    func save(_ value: GGTelegramAPI) throws {
        let attributes: [String: Any] = [
            kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
            kSecValueData as String: try value.encode()
        ]
        let query = self.query
        let status = SecItemAdd(query.merging(attributes) { _, rhs in rhs } as CFDictionary, nil)
        if status == errSecDuplicateItem {
            guard SecItemUpdate(query as CFDictionary, attributes as CFDictionary) == errSecSuccess else {
                throw Failure.keychain
            }
        } else if status != errSecSuccess {
            throw Failure.keychain
        }
        guard try self.load() == value else {
            throw Failure.keychain
        }
    }

    @MainActor func present(from host: UIViewController) {
        guard host.presentedViewController == nil else {
            return
        }
        let alert = UIAlertController(title: "Telegram API", message: "Enter your app credentials from my.telegram.org/apps. They stay in this iPhone’s Keychain.", preferredStyle: .alert)
        alert.addTextField { field in
            field.placeholder = "API ID"
            field.keyboardType = .numberPad
            field.accessibilityIdentifier = "Ghostgram.API.ID"
        }
        alert.addTextField { field in
            field.placeholder = "API Hash"
            field.keyboardType = .asciiCapable
            field.autocapitalizationType = .none
            field.autocorrectionType = .no
            field.isSecureTextEntry = true
            field.accessibilityIdentifier = "Ghostgram.API.Hash"
        }
        alert.addAction(UIAlertAction(title: "Cancel", style: .cancel))
        alert.addAction(UIAlertAction(title: "Save", style: .default) { [weak alert, weak host] _ in
            guard let fields = alert?.textFields, let host else {
                return
            }
            let message: String
            if let value = GGTelegramAPI(id: fields[0].text ?? "", hash: fields[1].text ?? "") {
                do {
                    try self.save(value)
                    GGLaunchDiagnostics.event("configuration.local-saved")
                    message = "Saved. Close Ghostgram from the app switcher and reopen it to use the new credentials."
                } catch {
                    GGLaunchDiagnostics.event("configuration.save-failed", type: .error)
                    message = "Cannot save to Keychain. Check your signing profile and try again."
                }
            } else {
                message = "Enter a positive API ID and a 32-digit hexadecimal API Hash."
            }
            let result = UIAlertController(title: "Telegram API", message: message, preferredStyle: .alert)
            result.addAction(UIAlertAction(title: "OK", style: .default))
            alert?.dismiss(animated: true) {
                host.present(result, animated: true)
            }
        })
        host.present(alert, animated: true)
    }
}

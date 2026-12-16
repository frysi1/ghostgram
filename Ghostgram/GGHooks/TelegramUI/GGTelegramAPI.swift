import Foundation

/// A public IPA must not contain someone's my.telegram.org credentials.
struct GGTelegramAPI: Equatable {
    let id: Int32
    let hash: String

    init?(id: String, hash: String) {
        let digits = id.trimmingCharacters(in: .whitespacesAndNewlines)
        let hex = hash.trimmingCharacters(in: .whitespacesAndNewlines)
        guard digits.utf8.allSatisfy({ (48...57).contains($0) }),
              let value = Int32(digits), value > 0,
              hex.utf8.count == 32, hex.utf8.allSatisfy({
                  (48...57).contains($0) || (65...70).contains($0) || (97...102).contains($0)
              }), hex.contains(where: { $0 != "0" }) else {
            return nil
        }
        self.id = value
        self.hash = hex.lowercased()
    }

    init?(data: Data) {
        guard let fields = try? JSONDecoder().decode([String: String].self, from: data),
              let id = fields["api_id"], let hash = fields["api_hash"] else {
            return nil
        }
        self.init(id: id, hash: hash)
    }

    func encode() throws -> Data {
        return try JSONEncoder().encode(["api_id": String(self.id), "api_hash": self.hash])
    }
}

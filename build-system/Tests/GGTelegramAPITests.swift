import Foundation

@main
struct GGTelegramAPITests {
    static func main() throws {
        let hex = String(repeating: "Ab", count: 16)
        for id in ["", "0", "-1", "+1", "1.5", "2147483648", "1\n2", "０"] {
            precondition(GGTelegramAPI(id: id, hash: hex) == nil)
        }
        for hash in ["", String(repeating: "0", count: 32), String(hex.dropLast()), hex + "0", String(repeating: "z", count: 32)] {
            precondition(GGTelegramAPI(id: "1", hash: hash) == nil)
        }
        let pair = GGTelegramAPI(id: " 2147483647 ", hash: hex + "\n")!
        precondition(pair.id == Int32.max && pair.hash == hex.lowercased())
        let bytes = try pair.encode()
        precondition(GGTelegramAPI(data: bytes) == pair)
        precondition(GGTelegramAPI(data: Data("{}".utf8)) == nil)
        precondition(GGTelegramAPI(data: bytes.dropLast()) == nil)
        print("Telegram API format and storage round trip passed")
    }
}

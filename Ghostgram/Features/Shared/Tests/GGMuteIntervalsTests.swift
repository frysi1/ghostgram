import XCTest

final class GGMuteIntervalsTests: XCTestCase {
    func testOffPreservesTelegramOrder() {
        let presets: [Int32] = [3600, 28800, 86400, 604800]
        XCTAssertEqual(GGMuteIntervals.merge(presets, extra: []), presets)
    }

    func testOnAddsFourHoursWithoutDuplicatingBuiltInOptions() {
        let presets: [Int32] = [3600, 28800, 86400, 604800]
        let extra: [Int32] = [14400, 28800, 86400]
        let merged = GGMuteIntervals.merge(presets, extra: extra)
        XCTAssertEqual(merged, [3600, 14400, 28800, 86400, 604800])
        XCTAssertEqual(GGMuteIntervals.merge(merged, extra: extra), merged)
    }
}

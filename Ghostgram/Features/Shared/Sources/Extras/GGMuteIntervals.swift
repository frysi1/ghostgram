enum GGMuteIntervals {
    // Telegram 13.5 already offers eight hours and one day in both profile menus.
    static func merge(_ presets: [Int32], extra: [Int32]) -> [Int32] {
        guard !extra.isEmpty else { return presets }
        return Set(presets).union(extra).sorted()
    }
}

"""Check Ghostgram's feature wiring and Swift syntax without signing or resolving Bazel."""
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FEATURES = ROOT / "Ghostgram/Features"
REQUIRED = {
    "GhostMode", "AntiDelete", "Messages", "Appearance", "Interface", "Voice",
    "CameraMasks", "CallsMedia", "Security", "NetworkSpoof", "Vless",
    "ProfileExport", "Extras", "RegDate", "TikTok",
}


def check_features():
    build = (FEATURES / "BUILD").read_text()
    source = (FEATURES / "Sources/GGFeatures.swift").read_text()
    modules = REQUIRED | {p.parent.name for p in FEATURES.glob("*/BUILD") if p.parent.name != "Shared"}
    for feature in sorted(modules):
        module = "GG" + feature
        path = FEATURES / feature
        entry = (path / f"Sources/{module}Module.swift").read_text()
        checks = (
            (build, f'"//Ghostgram/Features/{feature}:{module}"'),
            ((path / "BUILD").read_text(), f'module_name = "{module}"'),
            (source, f"import {module}\n"),
            (source, f"{module}Module.register()"),
            (entry, f"public enum {module}Module "),
            (entry, "public static func register()"),
        )
        for text, token in checks:
            if text.count(token) != 1:
                raise SystemExit(f"{feature}: expected exactly one {token!r}")
        print(f"{module}: registration and target present")

    launch = (ROOT / "Ghostgram/GGHooks/TelegramUI/GGTelegramUIHooks.swift").read_text()
    if not re.search(r"GGCore\.bootstrap\(.*GGFeatures\.registerAll\(\).*GGCore\.runGlobalMigrations\(\).*GGHookRegistry\.freeze\(\)", launch, re.S):
        raise SystemExit("Check app bootstrap, feature registration, migrations and hook freeze order")


if __name__ == "__main__":
    check_features()
    files = sorted((ROOT / "Ghostgram").rglob("*.swift"))
    peer = ROOT / "submodules/TelegramUI/Components/PeerInfo"
    history = ROOT / "submodules/TelegramUI/Components/Chat/ChatHistoryListViewBackend"
    files.extend([
        history / "Sources/CoreListChatHistoryBackend.swift",
        history / "Tests/CoreListChatHistoryStaleUpdateTests.swift",
        ROOT / "submodules/SettingsUI/Sources/Data and Storage/ProxyListSettingsController.swift",
        peer / "PeerInfoScreen/Sources/PeerInfoScreenPerformButtonAction.swift",
        peer / "ProfileModel/Sources/ProfileMenus.swift",
        peer / "ProfileModel/Tests/ProfileMenusTests.swift",
        peer / "ProfileScreen/Sources/ProfileScreen.swift",
        peer / "ProfileScreen/Sources/ProfileScreenComponent.swift",
    ])
    subprocess.run(["swiftc", "-frontend", "-parse", *files], check=True)
    print(f"Parsed {len(files)} Swift files (no type checking)")

"""Compare source contracts against the last published 13.0 tree, including changes outside Ghostgram.

Run from the repository root with the reference commit available. This is a static
regression check. No code from the reference tree is executed.
"""
from collections import defaultdict
import io
import json
from pathlib import Path
import re
import subprocess
import tarfile

REFERENCE = "df95ba566c5f25a8f36de2b703bf070ca97c54ba"
SETTING = re.compile(r'\b(GG(?:Account)?Setting(?:<[^"\n]*?>)?)\("([^"]+)"\s*,\s*default:\s*(.*?)\)\s*(?://.*)?$')
ROW = re.compile(r'(?:id:\s*|(?:toggle|action|switchRow|slider|GGMenuSectionID|GGMenuTabID|GGMenuGroupID)\(\s*)"([a-zA-Z0-9.]+\.[a-zA-Z0-9.]+)"')
LANGUAGES = ("ar", "en", "ru", "uk")


def reference():
    archive = subprocess.check_output(["git", "archive", REFERENCE, "Ghostgram", "versions.json"])
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        if json.load(tar.extractfile("versions.json"))["app"] != "13.0":
            raise ValueError("Wrong baseline version")
        return {entry.name: tar.extractfile(entry).read().decode() for entry in tar
                if entry.isfile() and entry.name.endswith((".swift", ".json"))}


def working():
    return {str(p): p.read_text() for p in Path("Ghostgram").rglob("*")
            if p.suffix in (".swift", ".json") and p.is_file()}


def catalogs(files):
    result = {}
    for path, content in files.items():
        parts = path.split("/")
        if parts[:2] == ["Ghostgram", "Strings"] and path.endswith(".json") and parts[2] in LANGUAGES:
            for key, value in json.loads(content).items():
                result[parts[2] + "/" + key] = value
    return result


def entries(files):
    settings, rows, modules = {}, {}, {}
    activities = re.findall(r"^    case (\w+)$", files[
        "Ghostgram/Features/Shared/Sources/GhostMode/GhostModeSettings.swift"
    ].split("public enum GGGhostActivityKind:", 1)[1].split("public init(", 1)[0], re.M)
    if not activities:
        raise ValueError("Missing activity cases")
    for path, content in sorted(files.items()):
        if not path.endswith(".swift") or "/Tests/" in path or "/Generated/" in path:
            continue
        for line_num, line in enumerate(content.splitlines(), 1):
            if line.strip().startswith("//"):
                continue
            match = SETTING.search(line)
            if match:
                kind, key, initial = match.groups()
                keys = [key.replace(r"\(kind.rawValue)", activity) for activity in activities] if r"\(kind.rawValue)" in key else [key]
                for name in keys:
                    if name in settings:
                        raise ValueError("Duplicate setting " + name)
                    settings[name] = (kind, initial, path, line_num)
            for match in ROW.finditer(line):
                attrs = re.findall(r'\b(?:section|order): ([^,]+)', line)
                rows[match[1]] = (attrs, path, line_num, line.strip())
            if path.endswith("/Sources/GGFeatures.swift"):
                for name in re.findall(r"\bGG(\w+)Module\.register\(\)", line):
                    modules[name] = (path, line_num)
    return settings, rows, modules


def compare(original, current):
    errors = defaultdict(list)
    old, new = entries(original), entries(current)
    for count, what, baseline, target in [
        (2, "settings", old[0], new[0]), (1, "identifiers", old[1], new[1]),
        (0, "registered modules", old[2], new[2]),
        (None, "localized values", catalogs(original), catalogs(current))
    ]:
        print(f"{what}: {len(baseline)} baseline, {len(target)} current")
        for key, value in baseline.items():
            if key not in target:
                errors[what + " missing"].append(key)
            elif count is None and target[key] != value or count and target[key][:count] != value[:count]:
                errors[what + " changed"].append(key)
    return dict(errors)


if __name__ == "__main__":
    if json.loads(Path("versions.json").read_text())["app"] != "13.5":
        raise SystemExit("Expected Telegram 13.5")
    issues = compare(reference(), working())
    if issues:
        raise SystemExit(json.dumps(issues, ensure_ascii=False))

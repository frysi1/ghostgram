"""Inspect a built device IPA, retaining all runtime resources and executable permissions."""
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import plistlib
import shutil
import stat
import struct
import sys
import zipfile


APP = "Payload/Ghostgram.app"
ID = "org.ghostgram.app"
EXTENSIONS = {"Share", "NotificationContent", "NotificationService", "Widget", "BroadcastUpload", "SiriIntents"}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_mach(stream):
    # All products are thin in the project's arm64-only release configuration.
    magic, cpu, _, kind, count, size, _, _ = struct.unpack("<8I", stream.read(32))
    require(magic == 0xfeedfacf and cpu == 0x100000c, "Expected a thin arm64 Mach-O")
    require(kind in (2, 6), "Expected executable or dynamic library")
    require(0 < size < 16 * 1024 * 1024 and count <= size // 8, "Invalid load command table")
    commands = stream.read(size)
    require(len(commands) == size, "Truncated Mach-O")
    offset, platform = 0, None
    for _ in range(count):
        cmd, length = struct.unpack_from("<II", commands, offset)
        require(length >= 8 and offset + length <= size, "Malformed load command")
        if cmd == 0x32:  # LC_BUILD_VERSION
            platform = struct.unpack_from("<I", commands, offset + 8)[0]
        elif cmd == 0x25:  # LC_VERSION_MIN_IPHONEOS, pre-12 targets
            platform = 2
        offset += length
    require(platform == 2, "Not built for iOS devices")
    return "arm64/iphoneos"


def inspect(ipa):
    with zipfile.ZipFile(ipa) as archive:
        files = set(archive.namelist())
        require(len(files) == len(archive.infolist()), "Duplicate entries")
        require(all(not entry.startswith("/") and ".." not in PurePosixPath(entry).parts
                    for entry in files), "Unsafe path")
        require(not any(p.endswith(("/embedded.mobileprovision", "/_CodeSignature/CodeResources", ".p12", ".p8"))
                        for p in files), "Unexpected profile, signature or private key")
        require({p.split("/")[1] for p in files if p.startswith("Payload/") and p != "Payload/"} ==
                {"Ghostgram.app"}, "Expected a single application")
        require(archive.testzip() is None, "ZIP CRC mismatch")
        app = plistlib.loads(archive.read(APP + "/Info.plist"))
        require(app["CFBundleIdentifier"] == ID and app["DTPlatformName"] == "iphoneos", "Wrong app/platform")
        require(app["CFBundleShortVersionString"] == "13.5" and app["CFBundleVersion"], "Wrong version")
        require(app["CFBundlePackageType"] == "APPL", "Expected an application")
        resources = [p for p in files if p.startswith(APP + "/") and
                     (p.endswith(("/Assets.car", ".strings", ".storyboardc/Info.plist", ".metallib")))]
        require(any(p.endswith("/Assets.car") and archive.getinfo(p).file_size > 0 for p in resources),
                "Missing asset catalog")
        binaries, extensions = {}, set()
        frameworks = set()
        for path in sorted(files):
            if path == APP + "/Info.plist" or path.endswith((".appex/Info.plist", ".framework/Info.plist")):
                bundle = path.rsplit("/", 1)[0]
                info = plistlib.loads(archive.read(path))
                if bundle.endswith(".appex"):
                    require(info["CFBundleIdentifier"].startswith(ID + "."), "Unexpected extension bundle ID")
                    extensions.add(info["CFBundleIdentifier"][len(ID) + 1:])
                    require(info.get("NSExtension") or info.get("EXAppExtensionAttributes"), "Missing extension point")
                if bundle.endswith(".framework"):
                    frameworks.add(PurePosixPath(bundle).name)
                executable = info["CFBundleExecutable"]
                require("/" not in executable, "Malformed executable name")
                binary = bundle + "/" + executable
            elif path.endswith(".dylib") and path.startswith(APP + "/"):
                binary = path
            else:
                continue
            entry = archive.getinfo(binary)
            require(entry.external_attr >> 16 & 0o111, "Missing execute bit: " + binary)
            with archive.open(entry) as stream:
                binaries[binary] = check_mach(stream)
        require(EXTENSIONS <= extensions, "Missing extensions: " + str(EXTENSIONS - extensions))
        for name in ("TelegramCoreFramework", "TelegramUIFramework", "PostboxFramework", "GGXrayCore"):
            require(name + ".framework" in frameworks, "Missing framework: " + name)
        require(APP + "/Frameworks/GGXrayCore.framework/GGXrayCore" in binaries, "Xray missing")
        return {"bundle": ID, "version": app["CFBundleShortVersionString"], "build": app["CFBundleVersion"],
                "extensions": sorted(extensions), "platforms": binaries, "resource_files_checked": len(resources),
                "frameworks": sorted(frameworks)}


def package(source, target):
    # Recompress without rewriting binaries, changing modes or dropping locales, symbols or extensions.
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "x") as out:
        for original in src.infolist():
            if original.is_dir() or stat.S_ISLNK(original.external_attr >> 16):
                out.writestr(copy.copy(original), src.read(original))
                continue
            entry = copy.copy(original)
            entry.compress_type = zipfile.ZIP_DEFLATED
            with src.open(original) as reader, out.open(entry, "w") as writer:
                shutil.copyfileobj(reader, writer, 1024 * 1024)
    if target.stat().st_size >= source.stat().st_size:
        shutil.copyfile(source, target)
    report = inspect(target)
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target) as dst:
        def manifest(archive):
            return [(i.filename, i.file_size, i.CRC, i.external_attr) for i in archive.infolist()]
        require(manifest(src) == manifest(dst), "Contents or permissions changed during compression")
    sha = hashlib.sha256()
    with target.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(block)
    report.update(original_bytes=source.stat().st_size, bytes=target.stat().st_size, sha256=sha.hexdigest())
    return report


if __name__ == "__main__":
    print(json.dumps(package(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))

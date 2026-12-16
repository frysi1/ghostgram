import hashlib
import io
import os
from pathlib import Path
import plistlib
import secrets
import shutil
import stat
import struct
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import GGHostedConfig as config
import GGInspectIPA as ipa


def binary(platform=2, cpu=0x100000c):
    return struct.pack("<14I", 0xfeedfacf, cpu, 0, 2, 1, 24, 0, 0, 0x32, 24, platform, 0, 0, 0)


def fixture(path, omit=None, signed=False, mode=0o755):
    with zipfile.ZipFile(path, "w") as archive:
        def bundle(prefix, identifier, **fields):
            executable = Path(prefix).stem
            info = dict(CFBundleIdentifier=identifier, CFBundleExecutable=executable, **fields)
            archive.writestr(prefix + "/Info.plist", plistlib.dumps(info))
            entry = zipfile.ZipInfo(prefix + "/" + executable)
            entry.external_attr = (stat.S_IFREG | mode) << 16
            archive.writestr(entry, binary())
        bundle(ipa.APP, ipa.ID, CFBundlePackageType="APPL", DTPlatformName="iphoneos",
               CFBundleShortVersionString="13.5", CFBundleVersion="12")
        for name in ipa.EXTENSIONS:
            if name != omit:
                bundle(ipa.APP + "/PlugIns/" + name + ".appex", ipa.ID + "." + name, NSExtension={"marker": True})
        for name in ("TelegramCoreFramework", "TelegramUIFramework", "PostboxFramework", "GGXrayCore"):
            if name != omit:
                bundle(ipa.APP + "/Frameworks/" + name + ".framework", ipa.ID + "." + name)
        archive.writestr(ipa.APP + "/Assets.car", b"x" * 10000)
        if signed:
            archive.writestr(ipa.APP + "/embedded.mobileprovision", b"fixture")


class PackageTests(unittest.TestCase):
    def test_bad_platform_architecture_and_header_rejected(self):
        for data in (binary(7), binary(cpu=0x1000007), binary()[:40]):
            with self.assertRaises(ValueError):
                ipa.check_mach(io.BytesIO(data))

    def test_compression_preserves_ipa_and_hashes_inner_file(self):
        with tempfile.TemporaryDirectory() as work:
            source, target = Path(work) / "old.ipa", Path(work) / "new.ipa"
            fixture(source)
            report = ipa.package(source, target)
            self.assertLess(report["bytes"], report["original_bytes"])
            self.assertEqual(report["bytes"], target.stat().st_size)
            self.assertEqual(report["sha256"], hashlib.sha256(target.read_bytes()).hexdigest())

    def test_no_profile_missing_code_or_missing_extension(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "bad.ipa"
            for args in (dict(signed=True), dict(omit="GGXrayCore"), dict(omit="Widget"), dict(mode=0o644)):
                fixture(source, **args)
                with self.assertRaises(ValueError):
                    ipa.inspect(source)

    def test_personal_mode_fails_closed(self):
        env = dict(TELEGRAM_API_ID="123", TELEGRAM_API_HASH=secrets.token_hex(16))
        self.assertEqual(config.configured({}, True, env)["api_id"], "123")
        self.assertEqual(config.configured({}, False, env)["api_id"], "0")
        for bad in (dict(TELEGRAM_API_ID="0"), dict(TELEGRAM_API_HASH="0" * 32),
                    dict(TELEGRAM_API_HASH=""), dict(TELEGRAM_API_ID="2147483648")):
            with self.assertRaises(ValueError):
                config.configured({}, True, {**env, **bad})
        for value in ("", "too-short", "x" * 24 + "\n"):
            with self.assertRaises(ValueError):
                config.password(dict(GG_IPA_PASSWORD=value))

    @unittest.skipUnless(shutil.which("7zz"), "requires 7-Zip")
    def test_personal_artifact_requires_password(self):
        with tempfile.TemporaryDirectory() as work:
            source, target = Path(work) / "app.ipa", Path(work) / "private.zip"
            fixture(source)
            config.protect(source, target, dict(PATH=os.environ["PATH"], GG_IPA_PASSWORD=secrets.token_hex(20)))
            with zipfile.ZipFile(target) as archive, self.assertRaises(RuntimeError):
                archive.read(source.name)

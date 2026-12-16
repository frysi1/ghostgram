"""Generate an ignored build config. Do not print secrets or put them in process arguments."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile


def configured(template, personal, env):
    values = dict(template, api_id="0", api_hash="0" * 32, team_id="0000000000")
    if personal:
        api_id = env.get("TELEGRAM_API_ID", "")
        api_hash = env.get("TELEGRAM_API_HASH", "")
        if not re.fullmatch(r"[1-9][0-9]{0,9}", api_id) or int(api_id) > 2147483647:
            raise ValueError("TELEGRAM_API_ID must be a positive Int32")
        if not re.fullmatch("[0-9a-fA-F]{32}", api_hash) or api_hash == "0" * 32:
            raise ValueError("Invalid TELEGRAM_API_HASH")
        values.update(api_id=api_id, api_hash=api_hash.lower())
    return values


def password(env):
    secret = env.get("GG_IPA_PASSWORD", "")
    if not re.fullmatch(r"[!-~]{20,128}", secret):
        raise ValueError("Use a random 20-128 character ASCII GG_IPA_PASSWORD without spaces")
    return (secret + "\n").encode()


def protect(ipa, destination, env):
    if destination.exists():
        raise FileExistsError("Refusing to reuse an encrypted archive")
    secret = password(env)
    # The pinned 7zz reads one line from stdin. Never expose the passphrase in argv.
    for args in (["a", "-tzip", "-mem=AES256", "-mx=0", "-p", destination, ipa], ["t", destination]):
        subprocess.run(["7zz", *args], input=secret, check=True, env={"PATH": env["PATH"]})
    with zipfile.ZipFile(destination) as package:
        info = package.getinfo(ipa.name)
        if len(package.namelist()) != 1 or info.compress_type != 99 or not info.flag_bits & 1:
            raise ValueError("Expected one encrypted IPA in a WinZip AES archive")


if __name__ == "__main__":
    os.umask(0o077)
    directory = Path(__file__).resolve().parent
    mode = sys.argv[1]
    if mode == "protect":
        protect(Path(sys.argv[2]), Path(sys.argv[3]), os.environ)
    elif mode in ("public", "personal", "check"):
        template = json.loads((directory / "ghostgram-configuration.example.json").read_text())
        config = configured(template, mode != "public", os.environ)
        if mode == "check":
            password(os.environ)
            print("Private build inputs present and well formed. Telegram has not verified them.")
        else:
            with (directory / "ghostgram-configuration.json").open("x") as out:
                json.dump(config, out)
    else:
        sys.exit("Unknown configuration mode")

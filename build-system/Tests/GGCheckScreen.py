"""CPU-based OCR for hosted macOS machines on which Vision raises an error."""
from pathlib import Path
import subprocess
import sys


def verify(path, text):
    expected = ["ghostgram", "storage" if path.name == "storage-error.png" else "start messaging"]
    content = " ".join(text.lower().split())
    missing = [label for label in expected if label not in content]
    print(f"Tesseract {path.name} missing labels: {missing}")
    if missing:
        raise ValueError(f"{path.name} did not show the expected interface")


if __name__ == "__main__":
    files = [Path(arg) for arg in sys.argv[1:]]
    if sorted(p.name for p in files) != sorted(["storage-error.png", "private-10.png", "private-25.png",
                                                "reopen.png", "default.png"]):
        raise SystemExit("Require the complete set of five settled screenshots")
    for frame in files:
        verify(frame, subprocess.check_output(["tesseract", str(frame), "stdout", "-l", "eng"], text=True))

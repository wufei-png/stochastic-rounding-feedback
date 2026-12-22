"""Assemble the exact author source in a new directory using APT's own ZIP."""
import hashlib
import io
import os
from pathlib import Path
import shutil
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper/v7"
URL = "https://drive.google.com/uc?export=download&id=1RVzji6AdDbUVwm3pEi8ZamCeye9p6N91"
SHA = "3aec346dd67f099cbbbb92c6b37afb3c1e1c23faa0f5a9d456c6c25cbfa4c40a"


def archive():
    local = os.environ.get("APT_ZIP")
    if local:
        data = Path(local).read_bytes()
    else:
        try:
            with urllib.request.urlopen(URL, timeout=60) as response:
                data = response.read(2**20)
        except OSError as exc:
            raise SystemExit(f"APT download failed ({exc}). See paper/README.md for APT_ZIP.") from exc
    if hashlib.sha256(data).hexdigest() != SHA:
        raise SystemExit("Unexpected APT ZIP. See paper/README.md. Do not substitute a new template.")
    return zipfile.ZipFile(io.BytesIO(data))


def assemble(out):
    files = {name: digest for digest, name in
             (line.split("  ", 1) for line in (PAPER / "ORIGINAL.sha256").read_text().splitlines())}
    with archive() as z:
        # Only these two identified members are used. No arbitrary ZIP extraction.
        shutil.copytree(PAPER / "manuscript", out / "manuscript")
        for name in ("apt.cls", "APT.bst"):
            data = z.read("Templates and Style Files (2026 07 29)/" + name)
            path = "manuscript/" + name
            if hashlib.sha256(data).hexdigest() != files[path]:
                raise SystemExit("Unexpected APT file " + name)
            with (out / path).open("xb") as f:
                f.write(data)
    actual = {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (out / "manuscript").rglob("*") if p.is_file()}
    expected = {p: d for p, d in files.items() if p.startswith("manuscript/")}
    if len(expected) != 27 or actual != expected:
        raise SystemExit("Source does not match the frozen 27-file tree")
    print("Verified APT ZIP, two unmodified style files and all 27 source files.")


if __name__ == "__main__":
    assemble(Path(sys.argv[1]))

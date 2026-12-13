"""Install a pinned English to Turkish OPUS-MT model without executing remote code."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from subprocess import check_output
import hashlib

BASE = "https://huggingface.co/VoragoStudios/gct-opus-mt-tc-big-en-tr-ct2/resolve/db49d0e3e7a42967de5803d84e498bb9876f7d23/"
DEST = Path(__file__).parent / "models/opus-en-tr"
SIZE = 237977893
SHA = "a5a148aae553f2573fd1f9ba735a03385f050437f98e51f8b5c4e4f9c4de3719"

def fetch(name, *args):
    return check_output(["curl.exe", "-fsSL", "--proto", "=https", "--retry", "3",
                         "--max-time", "90", *args, BASE + name])

def part(start):
    end = min(SIZE, start + 8000000) - 1
    data = fetch("model.bin", "-r", f"{start}-{end}")
    if len(data) != end - start + 1:
        raise ValueError("Incomplete model download")
    return data

if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for name in ("source.spm", "target.spm", "config.json", "shared_vocabulary.json"):
        (DEST / name).write_bytes(fetch(name))
    with ThreadPoolExecutor(6) as pool:
        data = b"".join(pool.map(part, range(0, SIZE, 8000000)))
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("Model checksum mismatch")
    (DEST / "model.tmp").write_bytes(data)
    (DEST / "model.tmp").replace(DEST / "model.bin")

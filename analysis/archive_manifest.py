"""Verify tracked archive content and protocol seals without opening held-out material."""
from pathlib import Path
from hashlib import sha256
root=Path(__file__).resolve().parents[1]
manifest=root/"results/ARCHIVE_SHA256.txt"
for line in manifest.read_text().splitlines():
    digest,relative=line.split("  ",1)
    path=root/relative
    if sha256(path.read_bytes()).hexdigest()!=digest:raise ValueError(relative)
print("Archive SHA-256 manifest verified.")

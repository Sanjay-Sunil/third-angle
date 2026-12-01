"""Task item record and dataset I/O."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class Item:
    id: str
    family: str                 # count | match | mirror
    level: int                  # difficulty level 1..4
    seed: int
    question: str               # question shown with the image
    answer: str                 # canonical answer string
    answer_type: str            # int | choice | binary
    options: list[str] = field(default_factory=list)
    image: str = ""             # path relative to the dataset dir
    dials: dict = field(default_factory=dict)
    certificate: dict = field(default_factory=dict)
    text_only: str = ""         # the same task with geometry given as text (perception control)
    image_sha256: str = ""

    def to_json(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_dataset(items: list[Item], out_dir: Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "items.jsonl"
    with path.open("w") as f:
        for it in items:
            f.write(it.to_json() + "\n")
    manifest = out_dir / "manifest.sha256"
    with manifest.open("w") as f:
        for it in sorted(items, key=lambda i: i.id):
            f.write(f"{it.image_sha256}  {it.image}\n")
        f.write(f"{sha256_file(path)}  items.jsonl\n")
    return path


def read_dataset(path: Path) -> list[Item]:
    path = Path(path)
    if path.is_dir():
        path = path / "items.jsonl"
    return [Item(**json.loads(line)) for line in path.read_text().splitlines() if line.strip()]

"""Export items as Harbor task directories (the organisers' task interface).

Each task: instruction.md, task.toml, environment/Dockerfile (+ the image),
solution/solve.sh (oracle writes the answer), tests/test.sh (writes reward 1/0
to /logs/verifier/reward.txt). An oracle run scores 1.0 and a no-op run 0.0 by construction.
"""
from __future__ import annotations

import shutil
from pathlib import Path

from .items import read_dataset

TEST_SH = """#!/bin/bash
# Reward 1 if /app/answer.txt matches the certified answer (case-insensitive, trimmed), else 0.
mkdir -p /logs/verifier
expected='{answer}'
got=$(tr -d '[:space:]' < /app/answer.txt 2>/dev/null | tr '[:upper:]' '[:lower:]')
if [ "$got" = "$(echo "$expected" | tr '[:upper:]' '[:lower:]')" ]; then echo 1 > /logs/verifier/reward.txt; else echo 0 > /logs/verifier/reward.txt; fi
"""


def export(dataset: Path, out_dir: Path) -> int:
    dataset, out_dir = Path(dataset), Path(out_dir)
    items = read_dataset(dataset)
    for it in items:
        d = out_dir / it.id
        for sub in ("environment", "solution", "tests"):
            (d / sub).mkdir(parents=True, exist_ok=True)
        shutil.copy(dataset / it.image, d / "environment" / "image.png")
        (d / "instruction.md").write_text(
            f"# {it.id}\n\nLook at the image at `/app/image.png`.\n\n{it.question}\n\n"
            "Write only your final answer (one word, letter or integer) to `/app/answer.txt`.\n")
        (d / "task.toml").write_text(
            f'version = "1.0"\n\n[metadata]\nfamily = "{it.family}"\nlevel = {it.level}\nseed = {it.seed}\n'
            f'image_sha256 = "{it.image_sha256}"\n\n[verifier]\ntimeout_sec = 60\n\n[agent]\ntimeout_sec = 600\n')
        (d / "environment" / "Dockerfile").write_text(
            "FROM python:3.11-slim\nWORKDIR /app\nCOPY image.png /app/image.png\n")
        (d / "solution" / "solve.sh").write_text(f"#!/bin/bash\necho '{it.answer}' > /app/answer.txt\n")
        (d / "tests" / "test.sh").write_text(TEST_SH.format(answer=it.answer))
        for f in (d / "solution" / "solve.sh", d / "tests" / "test.sh"):
            f.chmod(0o755)
    return len(items)

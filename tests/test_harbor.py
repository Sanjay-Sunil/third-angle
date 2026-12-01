import subprocess

from thirdangle.generate import build
from thirdangle.harbor_export import export


def _run(task, cmd, tmp):
    """Simulate a Harbor trial locally: /app and /logs mapped into a temp root."""
    root = tmp / "root"
    (root / "app").mkdir(parents=True, exist_ok=True)
    (root / "logs").mkdir(exist_ok=True)
    script = (task / cmd).read_text().replace("/app", str(root / "app")).replace("/logs", str(root / "logs"))
    subprocess.run(["bash", "-c", script], check=True)
    return root


def test_oracle_one_nop_zero(tmp_path):
    ds = tmp_path / "ds"
    items = build(ds, 6, {"mirror": 1, "match": 1, "count": 1}, (1,), log=lambda *_: None)
    assert export(ds, tmp_path / "harbor") == 3
    for it in items:
        task = tmp_path / "harbor" / it.id
        for name, solve, want in (("oracle", True, "1"), ("nop", False, "0")):
            run_dir = tmp_path / f"{it.id}-{name}"
            root = run_dir / "root"
            if solve:
                _run(task, "solution/solve.sh", run_dir)
            else:
                (root / "app").mkdir(parents=True)
            _run(task, "tests/test.sh", run_dir)
            assert (root / "logs" / "verifier" / "reward.txt").read_text().strip() == want

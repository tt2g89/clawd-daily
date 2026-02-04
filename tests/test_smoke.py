#!/usr/bin/env python3

import os
import subprocess
import tempfile
from pathlib import Path


def run(cmd, cwd):
    p = subprocess.run(
        cmd,
        cwd=cwd,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return p.stdout.strip(), p.stderr.strip()


def main() -> int:
    repo_root = Path(__file__).resolve().parents[1]
    cli = ["python3", str(repo_root / "clawd_daily.py")]

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)

        # init should create memory/ and today's file
        out, err = run(cli + ["--root", str(root), "init"], cwd=repo_root)
        assert err == ""
        created = Path(out)
        assert created.exists()
        assert created.parent.name == "memory"
        text = created.read_text(encoding="utf-8")
        assert text.startswith("# ")

        # append should add a bullet
        out2, err2 = run(
            cli + ["--root", str(root), "append", "hello", "world"], cwd=repo_root
        )
        assert err2 == ""
        assert Path(out2).resolve() == created.resolve()
        text2 = created.read_text(encoding="utf-8")
        assert "- " in text2 and "hello world" in text2

        # list should show at least 1 file
        out3, err3 = run(cli + ["--root", str(root), "list", "-n", "5"], cwd=repo_root)
        assert err3 == ""
        assert len(out3.splitlines()) >= 1

        # summary should print something (the bullet line)
        out4, err4 = run(cli + ["--root", str(root), "summary", "-n", "1"], cwd=repo_root)
        assert "hello world" in out4

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Files named by the code must exist with that exact case: Linux cares."""

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = re.compile(r"""["' ]([\w./-]+\.(?:kv|ttf|mp3|webm|perspective))\b""")


def tracked_files():
    # Git's own list: a case-only rename can look right on Windows and not be committed.
    output = subprocess.run(
        ["git", "ls-files", "src"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return output.splitlines()


def references():
    sources = [
        *ROOT.glob("src/*.py"),
        *ROOT.glob("src/*.kv"),
        *ROOT.glob("src/*/*.launch"),
    ]
    for source in sources:
        for name in REFERENCE.findall(source.read_text(encoding="utf-8")):
            yield source.name, name


@pytest.mark.parametrize("source, name", sorted(set(references())))
def test_referenced_file_exists(source, name):
    matches = [
        path for path in tracked_files() if path.endswith("/" + name.split("/")[-1])
    ]
    assert matches, f"{source} refers to {name}, which is not in git"
    assert all(os.path.exists(ROOT / path) for path in matches)


@pytest.mark.parametrize("name", ["build.kv", "gps.kv"])
def test_layout_files_are_lowercase_in_git(name):
    assert f"src/{name}" in tracked_files()

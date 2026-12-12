"""Locate task packets in the source tree and frozen Docker contexts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUITE = ROOT / 'tasks'


def task_directory(suite: Path, task_id: str, role: str) -> Path:
    return suite / role / task_id


def corpus_project_directory(root: Path, project: str) -> Path:
    return root / project

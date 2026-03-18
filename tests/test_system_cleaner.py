import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from system_cleaner import SystemCleaner


def _make_file(path: Path, content: str = "x", age_days: int = 0) -> None:
    path.write_text(content, encoding="utf-8")
    if age_days:
        ts = time.time() - age_days * 24 * 60 * 60
        os.utime(path, (ts, ts))


def test_find_targets_respects_extension_and_age(tmp_path: Path):
    cleaner = SystemCleaner()
    cleaner.config["target_extensions"] = [".tmp", ".log"]
    cleaner.config["age_days_to_keep"] = 30
    cleaner._normalize_config()

    old_tmp = tmp_path / "old.tmp"
    recent_tmp = tmp_path / "recent.tmp"
    old_txt = tmp_path / "old.txt"

    _make_file(old_tmp, age_days=45)
    _make_file(recent_tmp, age_days=5)
    _make_file(old_txt, age_days=50)

    targets = cleaner.find_targets(str(tmp_path))
    paths = {Path(t["path"]).name for t in targets}

    assert "old.tmp" in paths
    assert "recent.tmp" not in paths
    assert "old.txt" not in paths


def test_clean_files_dry_run_does_not_delete(tmp_path: Path):
    cleaner = SystemCleaner()
    cleaner.config["dry_run"] = True
    cleaner.config["log_file"] = str(tmp_path / "log.jsonl")

    target = tmp_path / "delete_me.tmp"
    _make_file(target, age_days=35)

    targets = [
        {
            "path": str(target),
            "size_bytes": target.stat().st_size,
            "last_modified": "2020-01-01 00:00:00",
            "age_days": 35,
        }
    ]

    count, _size = cleaner.clean_files(targets, prompt_on_dry_run=False)

    assert count == 1  # count of would-delete items in dry-run mode
    assert target.exists()


def test_clean_files_delete_mode_removes_file(tmp_path: Path):
    cleaner = SystemCleaner()
    cleaner.config["dry_run"] = False
    cleaner.config["log_file"] = str(tmp_path / "log.jsonl")

    target = tmp_path / "old.log"
    _make_file(target, content="abc", age_days=90)

    targets = [
        {
            "path": str(target),
            "size_bytes": target.stat().st_size,
            "last_modified": "2020-01-01 00:00:00",
            "age_days": 90,
        }
    ]

    count, size = cleaner.clean_files(targets)

    assert count == 1
    assert size == 3
    assert not target.exists()

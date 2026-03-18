#!/usr/bin/env python3
"""System cleaner utility.

Scans a folder for files with target extensions older than a configured age.
Supports dry-run mode by default and optional deletion with confirmation.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
from typing import Any


class SystemCleaner:
    def __init__(self) -> None:
        # Defaults can be overridden by config file and CLI args
        self.config: dict[str, Any] = {
            "target_extensions": [".tmp", ".log", ".bak", ".swp", ".pyc"],
            "age_days_to_keep": 30,
            "dry_run": True,
            "log_file": "cleaner_log.json",
        }

    def load_config_from_file(self, filepath: str = "config_cleaner.json") -> None:
        """Load configuration from JSON file if it exists."""
        config_path = Path(filepath)
        if not config_path.exists():
            return

        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[-] Error loading config file {filepath}: {exc}")
            return

        if not isinstance(data, dict):
            print(f"[-] Ignoring config file {filepath}: root JSON value must be an object")
            return

        self.config.update(data)
        self._normalize_config()
        print(f"[+] Loaded configuration from {filepath}")
        print(f"    Dry Run Mode: {self.config['dry_run']}")
        print(f"    Target Age: {self.config['age_days_to_keep']} days")

    def _normalize_config(self) -> None:
        exts = self.config.get("target_extensions", [])
        if not isinstance(exts, list):
            exts = [str(exts)]

        normalized_exts: list[str] = []
        for ext in exts:
            e = str(ext).strip().lower()
            if not e:
                continue
            if not e.startswith("."):
                e = f".{e}"
            normalized_exts.append(e)
        self.config["target_extensions"] = sorted(set(normalized_exts))

        try:
            self.config["age_days_to_keep"] = max(0, int(self.config.get("age_days_to_keep", 30)))
        except (TypeError, ValueError):
            self.config["age_days_to_keep"] = 30

        self.config["dry_run"] = bool(self.config.get("dry_run", True))

    def find_targets(self, root_folder: str = ".") -> list[dict[str, Any]]:
        """Scan folder recursively and return files matching extension/age criteria."""
        root = Path(root_folder)
        targets: list[dict[str, Any]] = []

        if not root.exists() or not root.is_dir():
            print(f"[-] Folder does not exist or is not a directory: {root}")
            return targets

        print(f"\n--- Scanning: {root.resolve()} ---")

        now = dt.datetime.now()

        for filepath in root.rglob("*"):
            if not filepath.is_file():
                continue

            if filepath.suffix.lower() not in self.config["target_extensions"]:
                continue

            try:
                stat = filepath.stat()
                modified = dt.datetime.fromtimestamp(stat.st_mtime)
                age_days = (now - modified).days
            except OSError:
                continue

            if age_days > self.config["age_days_to_keep"]:
                targets.append(
                    {
                        "path": str(filepath),
                        "size_bytes": int(stat.st_size),
                        "last_modified": modified.strftime("%Y-%m-%d %H:%M:%S"),
                        "age_days": age_days,
                    }
                )

        return targets

    def _delete_targets(self, targets: list[dict[str, Any]]) -> tuple[int, int]:
        deleted_count = 0
        total_size_freed = 0

        for item in targets:
            filepath = Path(item["path"])
            try:
                filepath.unlink(missing_ok=False)
                print(f"[x] DELETED: {filepath}")
                deleted_count += 1
                total_size_freed += int(item["size_bytes"])
                self.log_operation(filepath.name, "deleted", item)
            except FileNotFoundError:
                print(f"[-] File already missing: {filepath}")
            except PermissionError:
                print(f"[-] Permission denied for: {filepath}")
            except OSError as exc:
                print(f"[-] Failed to delete {filepath}: {exc}")

        return deleted_count, total_size_freed

    def clean_files(self, targets: list[dict[str, Any]], prompt_on_dry_run: bool = True) -> tuple[int, int]:
        """Delete targets or print dry-run information.

        Returns: (count, total_size_bytes) where values represent actual deletion
        in delete mode and estimated deletion in dry-run mode.
        """
        if not targets:
            print("[!] No old target files found.")
            return 0, 0

        estimated_size = sum(int(item["size_bytes"]) for item in targets)

        if self.config["dry_run"]:
            for item in targets:
                print(
                    "[i] [DRY RUN] Would delete: "
                    f"{item['path']} (Age: {item['age_days']} days, Size: {item['size_bytes']:,} bytes)"
                )
                self.log_operation(Path(item["path"]).name, "would_delete", item)

            print("\n--- End of Dry Run ---")
            print(f"[+] Total files that would be deleted: {len(targets)}")
            print(f"[+] Total space freed (est): {estimated_size / (1024 * 1024):.2f} MB")

            if prompt_on_dry_run:
                confirm = input("\nProceed with actual deletion? (y/n): ").strip().lower()
                if confirm == "y":
                    deleted_count, total_size_freed = self._delete_targets(targets)
                    print(
                        f"\n[+] Finished Cleaning. Deleted {deleted_count} files, "
                        f"freed {total_size_freed / (1024 * 1024):.2f} MB."
                    )
                    return deleted_count, total_size_freed
                print("[-] Operation cancelled by user.")

            return len(targets), estimated_size

        deleted_count, total_size_freed = self._delete_targets(targets)
        print(
            f"\n[+] Finished Cleaning. Deleted {deleted_count} files, "
            f"freed {total_size_freed / (1024 * 1024):.2f} MB."
        )
        return deleted_count, total_size_freed

    def log_operation(self, filename: str, action: str, details: dict[str, Any]) -> None:
        """Append operation to JSON lines log file."""
        try:
            log_path = Path(self.config["log_file"])
            entry = {
                "timestamp": dt.datetime.now().isoformat(),
                "file": filename,
                "action": action,
                "details": details,
            }
            with log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry) + "\n")
        except Exception as exc:
            print(f"[-] Could not write to log file: {exc}")

    def parse_args(self) -> argparse.Namespace:
        parser = argparse.ArgumentParser(description="System Cleaner: Remove old temp/log files")
        parser.add_argument("--folder", type=str, default=".", help="Folder to scan (default: current dir)")
        parser.add_argument("--delete", action="store_true", help="Delete without dry-run prompt")
        parser.add_argument(
            "--extensions",
            type=str,
            default=None,
            help="Comma-separated extensions (e.g., .tmp,.bak). If omitted, uses config/defaults.",
        )
        parser.add_argument(
            "--config",
            type=str,
            default="config_cleaner.json",
            help="Path to JSON config file (default: config_cleaner.json)",
        )
        return parser.parse_args()

    def run(self) -> None:
        args = self.parse_args()

        # Load config then apply CLI overrides
        self.load_config_from_file(args.config)

        if args.extensions is not None:
            self.config["target_extensions"] = [e.strip() for e in args.extensions.split(",") if e.strip()]

        if args.delete:
            self.config["dry_run"] = False
            print("[!] Running in DIRECT DELETE mode.")

        self._normalize_config()

        print("\n========================================")
        print("       SYSTEM CLEANER TOOLS v1.1")
        print("========================================")

        targets = self.find_targets(args.folder)
        if targets:
            self.clean_files(targets, prompt_on_dry_run=not args.delete)
        else:
            print("[!] Scan complete. No files matched criteria.")


if __name__ == "__main__":
    cleaner = SystemCleaner()
    cleaner.run()

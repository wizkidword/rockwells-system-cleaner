# System Cleaner (Audited)

Safer, tested version of `system_cleaner.py`.

## What it does
- Recursively scans a folder for old files by extension and age
- Defaults to **dry run** (no deletion)
- Can delete directly with `--delete`
- Logs actions to JSONL (`cleaner_log.json` by default)

## Usage
```bash
python3 system_cleaner.py
python3 system_cleaner.py --folder /path/to/scan
python3 system_cleaner.py --extensions .tmp,.log,.bak
python3 system_cleaner.py --delete --folder /path/to/scan
python3 system_cleaner.py --config config_cleaner.json
```

## Config file (optional)
Create `config_cleaner.json`:
```json
{
  "target_extensions": [".tmp", ".log", ".bak"],
  "age_days_to_keep": 30,
  "dry_run": true,
  "log_file": "cleaner_log.json"
}
```

CLI args override config values.

## Tests
```bash
python3 -m py_compile system_cleaner.py
pytest -q
```

No third-party dependencies are required.

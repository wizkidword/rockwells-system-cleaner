# Audit Notes: system_cleaner.py

## Summary
The original script had good intent but several correctness and safety issues. This audited version preserves behavior (find old temp/log-like files and clean them) while making execution safer and more predictable.

## Key issues found in original script
1. `--folder` argument was parsed but ignored (`run()` always scanned `.`).
2. `--extensions` default (`.tmp,.log`) unintentionally overwrote configured/default extension list every run.
3. Dry-run estimated freed space printed as `0` due to not summing file sizes in dry-run path.
4. Dry-run confirmation flow had broken logic:
   - toggled `dry_run` then reloaded config (could undo toggle),
   - returned targets but caller didn’t process return value.
5. Config validation/normalization was weak (bad extension formats, invalid age types).
6. Logging stored `details` as stringified dict, reducing machine-readability.

## Fixes applied
- Honored `--folder` in the actual scan.
- Made `--extensions` optional (`None` default) so defaults/config remain unless explicitly provided.
- Added config normalization:
  - extension canonicalization (lowercase, leading dot, dedupe),
  - robust integer parsing for age with floor at `0`,
  - stable boolean handling for dry-run.
- Reworked dry-run flow to be deterministic:
  - show targets and estimated size,
  - optional confirmation triggers deletion in same run.
- Structured operation logging with JSON objects (not stringified detail payloads).
- Added type hints and modular deletion helper for maintainability.

## Safety posture
- Still defaults to dry-run.
- Direct deletion requires `--delete` or explicit confirmation.
- Permission and OS errors are handled per-file without crashing run.

## Backwards-compatible behavior retained
- Recursive file scan.
- Extension + age based filtering.
- Human-readable console output.
- JSON-lines operation logging.

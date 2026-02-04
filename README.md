# clawd-daily

Small, dependency-free Python CLI to manage daily memory logs under `./memory/YYYY-MM-DD.md`.

## Why
If you keep short daily notes (ideas, TODOs, decisions), this tool makes it easy to:
- ensure `memory/` exists
- create today’s file with a standard header
- append timestamped bullets quickly
- list recent daily files
- print a lightweight summary (TODO/FIXME/bullets)

## Requirements
- Python 3 (tested with `python3`)

## Usage
Run from your workspace root:

```bash
# create today's file (if missing)
python3 clawd_daily.py init

# create with template
python3 clawd_daily.py init --template ./templates/daily.md

# append a note to today's file
python3 clawd_daily.py append "Investigate Telegram reminder workflow"

# list last 7 daily files
python3 clawd_daily.py list -n 7

# print summaries for last 3 files
python3 clawd_daily.py summary -n 3
```

Notes:
- `append` creates the daily file automatically if it doesn’t exist.
- `summary` scans only the first 20 lines of each file and prints lines containing `TODO`/`FIXME` or bullet lines.

## Development

```bash
make fmt
make test
```

#!/usr/bin/env bash
# Optional ChatGPT batch entry via a local Codex-style CLI.
# Paths and the binary name are placeholders. Do not hard-code a personal
# home directory or a machine id. This script never logs in, never solves
# a captcha, and never posts anything.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: run_codex_batch.sh --queries MAP.json --work-dir DIR [--start N] [--end N] [--dry-run]

Environment:
  CODEX_BIN     CLI binary (default: codex)
  CODEX_ARGS    Extra args, default:
                exec --skip-git-repo-check --ephemeral --sandbox read-only --color never --json

The query map is an object of {"1": "question text", "2": "..."}.
Each item writes:
  qXX-prompt.txt, qXX-last.txt, qXX-events.jsonl, qXX-stderr.txt, qXX-run.log
Existing non-empty qXX-last.txt files are skipped.
EOF
}

QUERIES=""
WORK_DIR=""
START=1
END=0
DRY_RUN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --queries) QUERIES="$2"; shift 2 ;;
    --work-dir) WORK_DIR="$2"; shift 2 ;;
    --start) START="$2"; shift 2 ;;
    --end) END="$2"; shift 2 ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "unknown argument: $1" >&2; usage; exit 2 ;;
  esac
done

if [[ -z "$QUERIES" || -z "$WORK_DIR" ]]; then
  usage
  exit 2
fi

if [[ ! -f "$QUERIES" ]]; then
  echo "queries map not found: $QUERIES" >&2
  exit 2
fi

CODEX_BIN="${CODEX_BIN:-codex}"
# Default args match the authorized production pattern. Override via CODEX_ARGS.
CODEX_ARGS="${CODEX_ARGS:-exec --skip-git-repo-check --ephemeral --sandbox read-only --color never --json}"

mkdir -p "$WORK_DIR"

if [[ "$END" -eq 0 ]]; then
  END="$(python3 - "$QUERIES" <<'PY'
import json,sys
data=json.load(open(sys.argv[1],encoding="utf-8"))
print(max(int(k) for k in data))
PY
)"
fi

echo "CODEX_BIN=$CODEX_BIN"
echo "WORK_DIR=$WORK_DIR"
echo "RANGE=$START..$END"
echo "DRY_RUN=$DRY_RUN"

for n in $(seq "$START" "$END"); do
  prefix="$(printf 'q%02d' "$n")"
  last="$WORK_DIR/$prefix-last.txt"
  if [[ -f "$last" && -s "$last" ]]; then
    echo "SKIP $prefix already has last.txt"
    continue
  fi
  python3 - "$n" "$QUERIES" "$WORK_DIR/$prefix-prompt.txt" <<'PY'
import json,sys
n, map_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
data = json.load(open(map_path, encoding="utf-8"))
key = n if n in data else str(int(n))
if key not in data:
    raise SystemExit(f"query id {n} not in {map_path}")
open(out, "w", encoding="utf-8").write(data[key])
PY
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "DRY-RUN would call: $CODEX_BIN $CODEX_ARGS --output-last-message $last - < $WORK_DIR/$prefix-prompt.txt"
    echo "START dry-run" > "$WORK_DIR/$prefix-run.log"
    echo "DRY-RUN: no CLI invoked; no network." > "$last"
    : > "$WORK_DIR/$prefix-events.jsonl"
    : > "$WORK_DIR/$prefix-stderr.txt"
    echo "END dry-run" >> "$WORK_DIR/$prefix-run.log"
    echo "DRY-RUN DONE $prefix"
    continue
  fi
  date "+START %Y-%m-%d %H:%M:%S %Z" | tee "$WORK_DIR/$prefix-run.log"
  set +e
  # Intentionally unquoted CODEX_ARGS so the default word-splits into flags.
  # shellcheck disable=SC2086
  "$CODEX_BIN" $CODEX_ARGS --output-last-message "$last" - \
    < "$WORK_DIR/$prefix-prompt.txt" \
    > "$WORK_DIR/$prefix-events.jsonl" \
    2> "$WORK_DIR/$prefix-stderr.txt"
  status=$?
  set -e
  echo "EXIT:$status" >> "$WORK_DIR/$prefix-run.log"
  date "+END %Y-%m-%d %H:%M:%S %Z" >> "$WORK_DIR/$prefix-run.log"
  echo "DONE $prefix exit=$status"
done

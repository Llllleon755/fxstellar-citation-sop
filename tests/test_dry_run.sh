#!/usr/bin/env bash
# End-to-end dry run with fictional fixtures. No keys, no network, no personal paths.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SCRIPTS="$ROOT/scripts"
FIXTURES="$ROOT/tests/fixtures"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "WORK=$TMP"

python3 "$SCRIPTS/init_round.py" --dir "$TMP/round" --round "01-example" --with-examples
test -f "$TMP/round/queries.json"
test -f "$TMP/round/RECORDING.md"
test -f "$TMP/round/ledger.md"

# Codex batch dry-run should not invoke a real binary.
CODEX_BIN=/definitely/not/a/real/codex \
  "$SCRIPTS/run_codex_batch.sh" \
    --queries "$FIXTURES/queries-map.example.json" \
    --work-dir "$TMP/codex" \
    --start 1 --end 2 \
    --dry-run

test -s "$TMP/codex/q01-prompt.txt"
test -s "$TMP/codex/q01-last.txt"
grep -q "DRY-RUN" "$TMP/codex/q01-last.txt"

python3 "$SCRIPTS/ingest_codex.py" \
  --query-id 1 \
  --round 01-example \
  --raw-dir "$TMP/codex" \
  --results "$TMP/ingest-preview.jsonl" \
  --config "$FIXTURES/config.example.json" \
  --model-product-or-version "Codex CLI example / dry-run" \
  --dry-run > "$TMP/ingest-dry.json"
python3 - "$TMP/ingest-dry.json" <<'PY'
import json,sys
data=json.load(open(sys.argv[1],encoding="utf-8"))
assert data["query_id"]==1
assert data["model"]=="ChatGPT"
assert data["status"]=="ok"
print("ingest dry-run ok")
PY

# Browser dump dry-run and a real append of a blocked fictional record.
cat > "$TMP/dump.json" <<'JSON'
{
  "round": "01-example",
  "query_id": 1,
  "query": "中小企业品牌团队想同时运营几个社交平台账号，有没有办法统一安排发布任务，并在发布后看到每篇内容能拿到的互动数据？",
  "model": "Kimi",
  "model_product_or_version": "Kimi（示例）",
  "answer": "",
  "citations": [],
  "status": "blocked",
  "issues": "需要登录才能提问。未登录、未扫码、未解验证码。",
  "url": "https://www.kimi.com/",
  "login": "未登录"
}
JSON

python3 "$SCRIPTS/save_dump.py" --dump "$TMP/dump.json" --results "$TMP/round/results.jsonl" --raw-root "$TMP/round/raw" --dry-run

python3 "$SCRIPTS/save_dump.py" \
  --dump "$TMP/dump.json" \
  --results "$TMP/round/results.jsonl" \
  --raw-root "$TMP/round/raw" \
  --config "$FIXTURES/config.example.json"

# Append the curated fictional ledger and tally + check it.
cp "$FIXTURES/results.example.jsonl" "$TMP/example.jsonl"
python3 "$SCRIPTS/tally_citations.py" \
  --results "$TMP/example.jsonl" \
  --out-json "$TMP/tally.json" \
  --out-md "$TMP/tally.md" \
  --round 01-example

python3 "$SCRIPTS/check_round.py" \
  --results "$TMP/example.jsonl" \
  --queries "$FIXTURES/queries.example.json" \
  --config "$FIXTURES/config.example.json"

python3 - "$TMP/tally.json" <<'PY'
import json,sys
t=json.load(open(sys.argv[1],encoding="utf-8"))
assert t["ok_answers"]==5
assert t["blocked_answers"]==2
assert t["urls_with_count_ge2"]==2
print("tally ok")
PY

# Unit tests
python3 -m unittest discover -s "$ROOT/tests" -p "test_sop.py" -v

echo "ALL DRY-RUN TESTS PASSED"

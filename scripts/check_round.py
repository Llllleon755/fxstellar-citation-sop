#!/usr/bin/env python3
"""Validate a round ledger before anyone writes a delivery report."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import check_rows, iter_jsonl, load_config, load_json


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", required=True)
    parser.add_argument("--queries", help="queries.json, used to confirm query text was not rewritten")
    parser.add_argument("--config")
    args = parser.parse_args()
    config = load_config(Path(args.config) if args.config else None)
    rows = iter_jsonl(Path(args.results))
    queries = None
    if args.queries:
        data = load_json(Path(args.queries))
        queries = data["queries"] if isinstance(data, dict) and "queries" in data else data
    problems = check_rows(rows, queries=queries, models=config.get("models"))
    payload = {"rows": len(rows), "ok": not problems, "problems": problems}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())

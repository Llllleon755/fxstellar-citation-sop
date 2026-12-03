#!/usr/bin/env python3
"""Append one JSON record to a results.jsonl ledger. Never silently overwrite."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import append_record, load_config


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-file", required=True, help="JSON object to append")
    parser.add_argument("--results", required=True, help="Path to results.jsonl")
    parser.add_argument("--config", help="Optional config JSON (models, brand terms)")
    parser.add_argument(
        "--replace-blocked",
        action="store_true",
        help="If the same model+query_id is blocked, archive it and keep the new ok row",
    )
    parser.add_argument(
        "--archive",
        help="Where to append replaced blocked rows (default: results-replaced-blocked.jsonl next to --results)",
    )
    args = parser.parse_args()
    record = json.loads(Path(args.from_file).read_text(encoding="utf-8"))
    config = load_config(Path(args.config) if args.config else None)
    result = append_record(
        Path(args.results),
        record,
        models=config.get("models"),
        replace_blocked=args.replace_blocked,
        archive_path=Path(args.archive) if args.archive else None,
    )
    print(json.dumps(result, ensure_ascii=False))
    if result["action"] == "already_present":
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

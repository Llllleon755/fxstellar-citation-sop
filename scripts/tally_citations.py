#!/usr/bin/env python3
"""Build a citation tally JSON and Markdown ledger from results.jsonl."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import iter_jsonl, now_shanghai, render_tally_markdown, tally_records


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", required=True)
    parser.add_argument("--out-json", required=True)
    parser.add_argument("--out-md", required=True)
    parser.add_argument("--round", dest="round_id")
    args = parser.parse_args()
    results = Path(args.results)
    rows = iter_jsonl(results)
    tally = tally_records(
        rows,
        round_id=args.round_id,
        as_of=f"{now_shanghai()} Asia/Shanghai",
        source=str(results),
    )
    out_json = Path(args.out_json)
    out_md = Path(args.out_md)
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(tally, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    out_md.write_text(render_tally_markdown(tally), encoding="utf-8")
    print(
        json.dumps(
            {
                "ok_answers": tally["ok_answers"],
                "blocked_answers": tally["blocked_answers"],
                "unique_urls": tally["unique_urls"],
                "urls_with_count_ge2": tally["urls_with_count_ge2"],
                "brand_mentions": len(tally["brand_mentions"]),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

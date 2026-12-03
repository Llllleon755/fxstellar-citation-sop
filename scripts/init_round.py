#!/usr/bin/env python3
"""Create an empty round directory from the templates. No network calls."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import now_shanghai

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dir", required=True, help="Directory to create, e.g. ./rounds/03")
    parser.add_argument("--round", dest="round_id", required=True)
    parser.add_argument(
        "--with-examples",
        action="store_true",
        help="Copy example queries (fictional). Default is an empty queries skeleton plus recording notes.",
    )
    args = parser.parse_args()
    dest = Path(args.dir)
    if dest.exists() and any(dest.iterdir()):
        raise SystemExit(f"{dest} already exists and is not empty")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "raw").mkdir(exist_ok=True)
    recording = (TEMPLATES / "recording.example.md").read_text(encoding="utf-8")
    recording = recording.replace("（示例轮次，虚构）", f"（第 {args.round_id} 轮）")
    (dest / "RECORDING.md").write_text(recording, encoding="utf-8")
    if args.with_examples:
        shutil.copy(TEMPLATES / "queries.example.json", dest / "queries.json")
        shutil.copy(TEMPLATES / "queries.example.md", dest / "queries.md")
        shutil.copy(TEMPLATES / "config.example.json", dest / "config.json")
    else:
        empty = {
            "round": args.round_id,
            "prepared_at": now_shanghai(),
            "timezone": "Asia/Shanghai",
            "source": "请按官网公开口径撰写后，经当事人确认再开跑",
            "queries": [],
        }
        (dest / "queries.json").write_text(json.dumps(empty, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (dest / "queries.md").write_text(
            f"# 第 {args.round_id} 轮买家 Query\n\n待按官网公开口径撰写，并经当事人确认后再开跑。\n",
            encoding="utf-8",
        )
        shutil.copy(TEMPLATES / "config.example.json", dest / "config.json")
    (dest / "results.jsonl").touch()
    (dest / "ledger.md").write_text(
        (
            f"# 第 {args.round_id} 轮台账\n\n"
            f"- 创建时间：{now_shanghai()} Asia/Shanghai\n"
            "- 状态：尚未开跑\n"
            "- 本轮纠正（将写入 skills/ 规则，而不是只留在聊天里）：\n"
        ),
        encoding="utf-8",
    )
    print(str(dest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

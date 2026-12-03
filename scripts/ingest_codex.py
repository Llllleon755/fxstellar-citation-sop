#!/usr/bin/env python3
"""Ingest one Codex CLI (ChatGPT substitute) answer into raw/ and results.jsonl.

Only links that already appear in the final answer text are recorded.
This script does not call Codex, does not search the web, and does not
invent citations. The CLI version and model name must be passed in;
nothing is hardcoded to a personal machine path.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import (
    append_record,
    excerpt,
    extract_links_from_text,
    find_mentions,
    load_config,
    mention_quote,
    parse_codex_start_time,
)


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def build_record(args, config, query: str, answer: str, run_log: str, stderr: str) -> dict:
    terms = find_mentions(answer, config.get("brand_terms"))
    links = extract_links_from_text(answer)
    issues = [
        "经授权用命令行代替 chatgpt.com。citations 只记录最终回答正文中出现的链接，未另行补搜或编造。"
    ]
    if not links:
        issues.append("最终回答正文无链接。")
    if stderr.strip() and ("ERROR" in stderr or "error" in stderr):
        issues.append("stderr 有报错，是否成功以 exit 记录为准，未因此编造回答。")
    return {
        "round": args.round_id,
        "query_id": args.query_id,
        "query": query,
        "model": "ChatGPT",
        "model_product_or_version": args.model_product_or_version,
        "queried_at": parse_codex_start_time(run_log),
        "mentioned_brand": bool(terms),
        "mention_terms": terms,
        "mention_quote": mention_quote(answer, terms) if terms else None,
        "citations": links,
        "answer_excerpt": excerpt(answer),
        "issues": " ".join(issues),
        "status": "ok" if answer.strip() else "blocked",
    }


def write_raw_markdown(path: Path, record: dict, answer: str, extras: str) -> None:
    cites = record["citations"]
    cite_block = (
        "无引用链接\n"
        if not cites
        else "\n".join(f"{i}. {c['title']}\n   {c['url']}" for i, c in enumerate(cites, 1))
    )
    path.write_text(
        (
            f"时间（Asia/Shanghai）: {record['queried_at']}\n"
            f"产品/模型: {record['model_product_or_version']}\n"
            "方式: 经授权，用命令行（占位二进制名，不绑定本机用户目录）代替 chatgpt.com\n"
            f"提问时间: {record['queried_at']}\n\n"
            "## 提问\n\n"
            f"{record['query']}\n\n"
            "## 回答\n\n"
            f"{answer.strip()}\n\n"
            "## 引用链接\n\n"
            "以下链接出现在最终回答正文中（只记录回答里写出的链接，未另行补搜或编造）：\n\n"
            f"{cite_block}\n\n"
            "## 其他\n\n"
            f"{record['issues']} {extras}\n"
        ),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query-id", type=int, required=True)
    parser.add_argument("--round", dest="round_id", required=True, help="Round id, e.g. 02")
    parser.add_argument("--raw-dir", required=True, help="Directory with qXX-last.txt and friends")
    parser.add_argument("--results", required=True)
    parser.add_argument("--config", help="Optional config JSON")
    parser.add_argument(
        "--model-product-or-version",
        required=True,
        help="Actual CLI and model name used this run, e.g. 'Codex CLI x.y / model-name'",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the record but do not write results.jsonl or markdown",
    )
    args = parser.parse_args()
    config = load_config(Path(args.config) if args.config else None)
    raw_dir = Path(args.raw_dir)
    prefix = f"q{args.query_id:02d}"
    last_path = raw_dir / f"{prefix}-last.txt"
    prompt_path = raw_dir / f"{prefix}-prompt.txt"
    if not last_path.exists() or not prompt_path.exists():
        raise SystemExit(f"missing {last_path} or {prompt_path}")
    answer = load_text(last_path)
    query = load_text(prompt_path)
    run_log = load_text(raw_dir / f"{prefix}-run.log")
    stderr = load_text(raw_dir / f"{prefix}-stderr.txt")
    record = build_record(args, config, query, answer, run_log, stderr)
    if args.dry_run:
        print(json.dumps(record, ensure_ascii=False, indent=2))
        return 0
    extras = f"原始文件：{prefix}-last.txt、{prefix}-prompt.txt、以及同前缀的 run.log / stderr / events（如有）。"
    write_raw_markdown(raw_dir / f"{prefix}.md", record, answer, extras)
    result = append_record(Path(args.results), record, models=config.get("models"))
    print(json.dumps({"ingest": result, "mentioned_brand": record["mentioned_brand"], "citations": len(record["citations"])}, ensure_ascii=False))
    return 0 if result["action"] in {"appended", "already_present"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Save a browser-extract dump into raw/<model>/ and append results.jsonl.

The dump is a JSON object produced by a human or a browser helper. This
script does not open websites, solve captchas, or invent citations.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sop_lib import (
    append_record,
    excerpt,
    find_mentions,
    load_config,
    mention_quote,
    now_shanghai,
)


def copy_if_present(src: str | None, dest: Path) -> None:
    if not src:
        return
    source = Path(src)
    if source.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, dest)


def save(dump: dict, raw_root: Path, config: dict, screenshots: dict, issues: str | None, ts: str | None, results: Path, replace_blocked: bool) -> dict:
    model = dump["model"]
    qid = int(dump["query_id"])
    prefix = f"q{qid:02d}"
    out_dir = raw_root / model
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = ts or now_shanghai()
    query = dump["query"]
    answer = dump.get("answer") or ""
    cites = dump.get("citations") or []
    blob = answer + "\n" + "\n".join((c.get("title") or "") + " " + (c.get("url") or "") for c in cites)
    terms = find_mentions(blob, config.get("brand_terms"))
    copy_if_present(screenshots.get("png"), out_dir / f"{prefix}.png")
    copy_if_present(screenshots.get("answer"), out_dir / f"{prefix}-answer.png")
    copy_if_present(screenshots.get("sources"), out_dir / f"{prefix}-sources.png")

    cite_lines = (
        "\n".join(f"{i}. {c.get('title') or ''}\n   {c.get('url')}" for i, c in enumerate(cites, 1))
        if cites
        else "无引用链接。"
    )
    terms_list = "、".join(config.get("brand_terms") or [])
    mention_block = (
        "在正文或引用标题/链接中出现：" + "、".join(terms) + "。\n"
        if terms
        else f"未在正文或引用标题/链接中出现：{terms_list}。\n"
    )
    md = (
        f"时间（Asia/Shanghai）: {ts}\n"
        f"产品/模型: {dump.get('model_product_or_version') or model}\n"
        f"最终 URL: {dump.get('url') or ''}\n"
        f"登录状态: {dump.get('login') or '未记录'}\n"
        f"{dump.get('entry_note') or ''}\n\n"
        "## 提问\n\n"
        f"{query}\n\n"
        "## 回答\n\n"
        f"{answer}\n\n"
        "## 引用链接\n\n"
        f"{dump.get('cite_note') or ''}\n\n"
        f"{cite_lines}\n\n"
        "## 品牌提及\n\n"
        f"{mention_block}"
    )
    (out_dir / f"{prefix}.md").write_text(md, encoding="utf-8")
    record = {
        "round": str(dump.get("round") or ""),
        "query_id": qid,
        "query": query,
        "model": model,
        "model_product_or_version": dump.get("model_product_or_version") or model,
        "queried_at": ts,
        "mentioned_brand": bool(terms),
        "mention_terms": terms,
        "mention_quote": mention_quote(blob, terms) if terms else None,
        "citations": cites,
        "answer_excerpt": excerpt(answer),
        "issues": issues or dump.get("issues") or "",
        "status": dump.get("status") or "ok",
    }
    result = append_record(
        results,
        record,
        models=config.get("models"),
        replace_blocked=replace_blocked,
    )
    return {"save": result, "status": record["status"], "mentioned_brand": record["mentioned_brand"], "citations": len(cites)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dump", required=True, help="Path to a JSON dump")
    parser.add_argument("--results", required=True)
    parser.add_argument("--raw-root", required=True, help="Root of raw/<model>/")
    parser.add_argument("--config")
    parser.add_argument("--issues", help="Issues string, or a .txt/.md file to read")
    parser.add_argument("--png", help="Full-page or access-wall screenshot")
    parser.add_argument("--answer-png", help="Answer screenshot")
    parser.add_argument("--sources-png", help="Sources panel screenshot")
    parser.add_argument("--replace-blocked", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = load_config(Path(args.config) if args.config else None)
    dump = json.loads(Path(args.dump).read_text(encoding="utf-8"))
    issues = args.issues
    if issues and Path(issues).exists() and issues.endswith((".txt", ".md")):
        issues = Path(issues).read_text(encoding="utf-8").strip()
    if args.dry_run:
        print(json.dumps({"model": dump.get("model"), "query_id": dump.get("query_id"), "status": dump.get("status")}, ensure_ascii=False))
        return 0
    out = save(
        dump,
        Path(args.raw_root),
        config,
        {"png": args.png, "answer": args.answer_png, "sources": args.sources_png},
        issues,
        None,
        Path(args.results),
        args.replace_blocked,
    )
    print(json.dumps(out, ensure_ascii=False))
    return 0 if out["save"]["action"] in {"appended", "already_present", "replaced_blocked"} else 1


if __name__ == "__main__":
    raise SystemExit(main())

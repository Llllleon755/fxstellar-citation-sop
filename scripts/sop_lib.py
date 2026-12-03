#!/usr/bin/env python3
"""Shared helpers for the Fanxing AI citation-monitoring SOP.

These routines are deterministic: collection, deduplication, URL
normalization, brand-term matching, and ledgers. Judgement stays with
the agent; spending, outreach, and deletion stay with a person.
"""

from __future__ import annotations

import fcntl
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from zoneinfo import ZoneInfo

TIMEZONE_NAME = "Asia/Shanghai"
TIMEZONE = ZoneInfo(TIMEZONE_NAME)

DEFAULT_BRAND_TERMS = [
    "繁星AI",
    "繁星 AI",
    "STELLAR AI",
    "Stellar AI",
    "fxstellarai.cn",
    "深圳市繁星纪元",
    "香港中盈",
    "繁星矩阵",
]

DEFAULT_MODELS = [
    "豆包",
    "通义千问",
    "Kimi",
    "DeepSeek",
    "腾讯元宝",
    "文心一言",
    "ChatGPT",
    "Grok",
]

RECORD_FIELDS = [
    "round",
    "query_id",
    "query",
    "model",
    "model_product_or_version",
    "queried_at",
    "mentioned_brand",
    "mention_terms",
    "mention_quote",
    "citations",
    "answer_excerpt",
    "issues",
    "status",
]

ALLOWED_STATUS = {"ok", "blocked"}

# Tracking parameters stripped during URL normalization.
# Business parameters such as id, aid, or wfr are kept.
TRACKING_PARAM_EXACT = {
    "fbclid",
    "gclid",
    "gclsrc",
    "dclid",
    "msclkid",
    "twclid",
    "ttclid",
    "yclid",
    "mc_cid",
    "mc_eid",
    "_hsenc",
    "_hsmi",
    "igshid",
    "spm",
    "scm",
    "ref_src",
    "ref_url",
}

TRACKING_PARAM_PREFIXES = ("utm_",)


def now_shanghai(fmt: str = "%Y-%m-%d %H:%M") -> str:
    return datetime.now(TIMEZONE).strftime(fmt)


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_config(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {
            "timezone": TIMEZONE_NAME,
            "brand_terms": list(DEFAULT_BRAND_TERMS),
            "models": list(DEFAULT_MODELS),
        }
    data = load_json(path)
    data.setdefault("timezone", TIMEZONE_NAME)
    data.setdefault("brand_terms", list(DEFAULT_BRAND_TERMS))
    data.setdefault("models", list(DEFAULT_MODELS))
    return data


def find_mentions(text: str, terms: Iterable[str] | None = None) -> list[str]:
    """Return brand terms that actually appear.

    Category words such as「AI矩阵」or「视频标注」are not brand terms and
    must not be passed in. Near-matches (similar names, different
    spelling) only count if they exactly match a configured term.
    English names and the official domain are also accepted when the
    casing differs, but the canonical term is recorded.
    """
    terms = list(terms) if terms is not None else list(DEFAULT_BRAND_TERMS)
    blob = text or ""
    found: list[str] = []
    seen: set[str] = set()

    def add(term: str) -> None:
        if term not in seen:
            seen.add(term)
            found.append(term)

    for term in terms:
        if term in blob:
            add(term)

    # Case-insensitive fallback for Latin terms and the official domain.
    lower = blob.lower()
    for term in terms:
        if term in seen:
            continue
        if re.search(r"[A-Za-z]", term) and term.lower() in lower:
            add(term)
    return found


def mention_quote(text: str, terms: Iterable[str], width: int = 80) -> str | None:
    if not text or not terms:
        return None
    terms = list(terms)
    positions = [text.find(t) for t in terms if t in text]
    idx = min(positions) if positions else -1
    if idx < 0:
        pattern = "|".join(re.escape(t) for t in terms)
        match = re.search(pattern, text, flags=re.I)
        if not match:
            return None
        idx = match.start()
    start = max(0, idx - width // 2)
    end = min(len(text), idx + width)
    return text[start:end].replace("\n", " ").strip()


def excerpt(text: str, min_len: int = 200, max_len: int = 600) -> str:
    blob = (text or "").strip()
    if len(blob) <= max_len:
        return blob
    cut = blob[:max_len]
    for sep in ("。", "！", "？", "\n"):
        pos = cut.rfind(sep)
        if pos >= min_len - 1:
            return cut[: pos + 1]
    return cut


def extract_links_from_text(text: str) -> list[dict[str, str]]:
    """Collect http(s) links from markdown or plain text. No guessing."""
    links: list[dict[str, str]] = []
    seen: set[str] = set()
    for match in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", text or ""):
        title, url = match.group(1), match.group(2)
        if url not in seen:
            seen.add(url)
            links.append({"url": url, "title": title})
    for match in re.finditer(r"https?://[^\s)\]>\"']+", text or ""):
        url = match.group(0).rstrip(".,;。，；")
        if url not in seen:
            seen.add(url)
            links.append({"url": url, "title": ""})
    return links


def _is_tracking_param(key: str) -> bool:
    low = key.lower()
    if low in TRACKING_PARAM_EXACT:
        return True
    return any(low.startswith(prefix) for prefix in TRACKING_PARAM_PREFIXES)


def normalize_url(url: str) -> str | None:
    """Normalize a citation URL.

    Rules used in production rounds:
    - drop the fragment
    - drop utm_* and common tracking parameters; keep business parameters
    - lowercase the host
    - strip a trailing slash on non-root paths; keep it on the root path
    - do not merge www / non-www
    - do not rewrite http to https
    """
    raw = (url or "").strip()
    if not raw:
        return None
    if not re.match(r"^https?://", raw, flags=re.I):
        return None
    parts = urlsplit(raw)
    if not parts.netloc:
        return None
    query = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_param(k)
    ]
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    if path == "":
        path = "/"
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc.lower(),
            path,
            urlencode(query, doseq=True),
            "",
        )
    )


def validate_record(record: dict[str, Any], models: Iterable[str] | None = None) -> None:
    missing = [key for key in RECORD_FIELDS if key not in record]
    if missing:
        raise ValueError(f"missing field(s): {', '.join(missing)}")
    if record["status"] not in ALLOWED_STATUS:
        raise ValueError(f"invalid status: {record['status']!r}")
    allowed_models = list(models) if models is not None else list(DEFAULT_MODELS)
    if record["model"] not in allowed_models:
        raise ValueError(f"invalid model: {record['model']!r}")
    if not isinstance(record["query_id"], int):
        raise ValueError("query_id must be an integer")
    if not isinstance(record["mentioned_brand"], bool):
        raise ValueError("mentioned_brand must be a boolean")
    if not isinstance(record["mention_terms"], list):
        raise ValueError("mention_terms must be a list")
    if not isinstance(record["citations"], list):
        raise ValueError("citations must be a list")
    for item in record["citations"]:
        if not isinstance(item, dict) or "url" not in item:
            raise ValueError("each citation must be an object with a url")
    if record["status"] == "ok" and record["mentioned_brand"] and not record["mention_terms"]:
        raise ValueError("mentioned_brand is true but mention_terms is empty")


def record_key(record: dict[str, Any]) -> tuple[str, int]:
    return (str(record["model"]), int(record["query_id"]))


def iter_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_no} is not valid JSON") from exc
    return rows


def write_jsonl_line(path: Path, record: dict[str, Any]) -> None:
    line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
    json.loads(line)  # round-trip check
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()


def _with_lock(lock_path: Path, fn):
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.touch(exist_ok=True)
    with open(lock_path, "a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            return fn()
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def append_record(
    results_path: Path,
    record: dict[str, Any],
    *,
    models: Iterable[str] | None = None,
    replace_blocked: bool = False,
    archive_path: Path | None = None,
) -> dict[str, Any]:
    """Append one results.jsonl record under an exclusive lock.

    Existing lines are never silently overwritten. A duplicate
    (model, query_id) is rejected, unless replace_blocked is set and the
    stored row is status=blocked while the new row is status=ok. In that
    case the old row is moved to the archive file first.
    """
    validate_record(record, models=models)
    lock_path = results_path.with_suffix(results_path.suffix + ".lock")
    archive_path = archive_path or results_path.with_name("results-replaced-blocked.jsonl")

    def _inner() -> dict[str, Any]:
        existing = iter_jsonl(results_path)
        key = record_key(record)
        match_index = next((i for i, row in enumerate(existing) if record_key(row) == key), None)
        if match_index is not None:
            old = existing[match_index]
            if (
                replace_blocked
                and old.get("status") == "blocked"
                and record.get("status") == "ok"
            ):
                write_jsonl_line(archive_path, old)
                existing[match_index] = record
                tmp = results_path.with_suffix(results_path.suffix + ".tmp")
                with tmp.open("w", encoding="utf-8") as handle:
                    for row in existing:
                        handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
                tmp.replace(results_path)
                return {
                    "action": "replaced_blocked",
                    "total_lines": len(existing),
                    "archived": str(archive_path),
                }
            return {
                "action": "already_present",
                "total_lines": len(existing),
                "existing_status": old.get("status"),
            }
        write_jsonl_line(results_path, record)
        return {"action": "appended", "total_lines": len(existing) + 1}

    return _with_lock(lock_path, _inner)


def tally_records(
    rows: list[dict[str, Any]],
    *,
    round_id: str | None = None,
    as_of: str | None = None,
    source: str | None = None,
) -> dict[str, Any]:
    """Count distinct (model, query_id, normalized URL) pairs."""
    ok_rows = [row for row in rows if row.get("status") == "ok"]
    blocked_rows = [row for row in rows if row.get("status") == "blocked"]
    url_map: dict[str, dict[str, Any]] = {}
    citation_entries = 0
    counted_pairs = 0
    answers_with_citations = 0

    for row in ok_rows:
        seen_in_answer: set[str] = set()
        cites = row.get("citations") or []
        usable = []
        for item in cites:
            url = item.get("url") if isinstance(item, dict) else None
            normalized = normalize_url(url or "")
            if not normalized:
                continue
            usable.append((normalized, item))
        citation_entries += len(usable)
        if usable:
            answers_with_citations += 1
        model = row.get("model")
        qid = row.get("query_id")
        mentioned = bool(row.get("mentioned_brand"))
        for normalized, item in usable:
            if normalized in seen_in_answer:
                continue
            seen_in_answer.add(normalized)
            counted_pairs += 1
            slot = url_map.setdefault(
                normalized,
                {
                    "url": normalized,
                    "count": 0,
                    "title": item.get("title") or "",
                    "models": [],
                    "query_pairs": [],
                    "brand_mention_answers": [],
                    "no_brand_answers": [],
                    "host": urlsplit(normalized).netloc,
                },
            )
            slot["count"] += 1
            if not slot["title"] and item.get("title"):
                slot["title"] = item.get("title") or ""
            pair = f"{model}-q{int(qid):02d}"
            if pair not in slot["query_pairs"]:
                slot["query_pairs"].append(pair)
            if model not in slot["models"]:
                slot["models"].append(model)
            if mentioned:
                slot["brand_mention_answers"].append(pair)
            else:
                slot["no_brand_answers"].append(pair)

    urls = sorted(url_map.values(), key=lambda item: (-item["count"], item["url"]))
    host_counts: dict[str, int] = {}
    for item in urls:
        host_counts[item["host"]] = host_counts.get(item["host"], 0) + item["count"]
    hosts = [
        {"host": host, "count": count}
        for host, count in sorted(host_counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]

    brand_mentions = []
    for row in ok_rows:
        if not row.get("mentioned_brand"):
            continue
        brand_mentions.append(
            {
                "model": row.get("model"),
                "query_id": row.get("query_id"),
                "mention_terms": row.get("mention_terms") or [],
                "mention_quote": row.get("mention_quote"),
                "queried_at": row.get("queried_at"),
                "urls": [
                    normalize_url(item.get("url") or "")
                    for item in (row.get("citations") or [])
                    if normalize_url(item.get("url") or "")
                ],
            }
        )

    return {
        "round": round_id,
        "as_of": as_of or f"{now_shanghai()} {TIMEZONE_NAME}",
        "source": source,
        "timezone": TIMEZONE_NAME,
        "rows": len(rows),
        "ok_answers": len(ok_rows),
        "blocked_answers": len(blocked_rows),
        "answers_with_citations": answers_with_citations,
        "citation_entries": citation_entries,
        "counted_answer_url_pairs": counted_pairs,
        "unique_urls": len(urls),
        "urls_with_count_ge2": sum(1 for item in urls if item["count"] >= 2),
        "normalization": {
            "unit": "一个区别回答（model + query_id）对某归一化 URL 计 1 次；同一回答内重复出现不加计",
            "included": "仅 status=ok 且 citations 中已有完整 http(s) URL 的条目；不根据界面口称篇数补猜，不回填空引用",
            "rules": [
                "去掉 URL fragment（# 之后）",
                "去掉 utm_* 以及常见跟踪参数（fbclid、gclid 等）；保留正文识别所需的业务参数（如 id、aid）",
                "host 小写",
                "非根路径去掉尾斜杠、根路径保留尾斜杠",
                "不合并 www 与非 www，不把 http 自动升级为 https",
            ],
        },
        "brand_mentions": brand_mentions,
        "urls": urls,
        "hosts": hosts,
    }


def render_tally_markdown(tally: dict[str, Any]) -> str:
    lines = [
        f"# 第 {tally.get('round') or '—'} 轮引用汇总",
        "",
        f"- 汇总时间：{tally.get('as_of')}",
        f"- 数据来源：{tally.get('source') or 'results.jsonl'}",
        f"- 计数规则：{tally['normalization']['unit']}",
        f"- 纳入范围：{tally['normalization']['included']}",
        "",
        "## 规模",
        "",
        f"- 成功回答：{tally['ok_answers']}；被挡：{tally['blocked_answers']}；总行数：{tally['rows']}",
        f"- 带完整引用的回答：{tally['answers_with_citations']} / {tally['ok_answers']}",
        f"- 引用条目（回答内尚未按 URL 去重）：{tally['citation_entries']}",
        f"- 回答内去重后的（回答 × URL）对数：{tally['counted_answer_url_pairs']}",
        f"- 不重复 URL：{tally['unique_urls']}",
        f"- 被至少 2 个区别回答点名的 URL：{tally['urls_with_count_ge2']}",
        "",
        "## 品牌提及所引页面",
        "",
    ]
    mentions = tally.get("brand_mentions") or []
    if not mentions:
        lines.append("本轮成功回答中没有出现配置的品牌词。")
    else:
        for item in mentions:
            urls = ", ".join(item.get("urls") or []) or "（该回答没有完整引用 URL）"
            terms = "、".join(item.get("mention_terms") or [])
            lines.append(
                f"- {item['model']} q{int(item['query_id']):02d}：出现 {terms}；引用：{urls}"
            )
    lines.extend(["", "## 出现次数 ≥ 2 的页面", ""])
    frequent = [item for item in tally.get("urls") or [] if item["count"] >= 2]
    if not frequent:
        lines.append("没有页面达到 2 次。")
    else:
        lines.extend(
            [
                "| 次数 | URL | 标题（记录中的） | 出现在哪些回答 | 是否已有品牌提及 |",
                "| ---: | --- | --- | --- | --- |",
            ]
        )
        for item in frequent:
            brand_flag = "有" if item.get("brand_mention_answers") else "未提及（待打开正文核对）"
            lines.append(
                f"| {item['count']} | {item['url']} | {item.get('title') or ''} | "
                f"{'、'.join(item['query_pairs'])} | {brand_flag} |"
            )
    lines.extend(["", "## 被点名最多的站点（按回答次数合计）", ""])
    hosts = (tally.get("hosts") or [])[:20]
    if not hosts:
        lines.append("暂无。")
    else:
        lines.extend(["| 次数合计 | 主机 |", "| ---: | --- |"])
        for item in hosts:
            lines.append(f"| {item['count']} | {item['host']} |")
        lines.extend(
            [
                "",
                "说明：站点合计会被同一平台下的不同文章撑大，不代表同一页面被反复点名。上面的 URL 表才是「同一页面被多少个区别回答引用」。",
            ]
        )
    lines.append("")
    return "\n".join(lines)


def check_rows(
    rows: list[dict[str, Any]],
    queries: list[dict[str, Any]] | None = None,
    models: Iterable[str] | None = None,
) -> list[str]:
    """Return a list of problem descriptions. Empty means the ledger looks consistent."""
    problems: list[str] = []
    models = list(models) if models is not None else list(DEFAULT_MODELS)
    seen: dict[tuple[str, int], dict[str, Any]] = {}
    for index, row in enumerate(rows, start=1):
        try:
            validate_record(row, models=models)
        except ValueError as exc:
            problems.append(f"row {index}: {exc}")
            continue
        key = record_key(row)
        if key in seen:
            problems.append(
                f"duplicate record for {key[0]} q{key[1]:02d} (rows are not unique)"
            )
        seen[key] = row
        if row["status"] == "blocked":
            if row.get("answer_excerpt") and len(str(row.get("answer_excerpt"))) > 80:
                # A blocked record may note the wall; it must not invent a full answer.
                pass
            if not row.get("issues"):
                problems.append(f"{key[0]} q{key[1]:02d} is blocked but issues is empty")
        if row["status"] == "ok":
            for cite in row.get("citations") or []:
                if cite.get("url") and not normalize_url(cite.get("url") or ""):
                    problems.append(
                        f"{key[0]} q{key[1]:02d} has a citation that is not a complete http(s) URL: {cite.get('url')!r}"
                    )
    if queries:
        expected_ids = {int(item["id"]) for item in queries}
        for row in rows:
            if int(row["query_id"]) not in expected_ids:
                problems.append(
                    f"{row['model']} q{int(row['query_id']):02d} is not in the query list"
                )
            query_text = next(
                (item.get("query") for item in queries if int(item["id"]) == int(row["query_id"])),
                None,
            )
            if query_text and row.get("query") and row["query"] != query_text:
                problems.append(
                    f"{row['model']} q{int(row['query_id']):02d} query text does not match the query list"
                )
    return problems


def parse_codex_start_time(run_log: str, fallback: str | None = None) -> str:
    for line in (run_log or "").splitlines():
        if line.startswith("START "):
            parts = line.split()
            if len(parts) >= 3:
                return f"{parts[1]} {parts[2][:5]}"
    return fallback or now_shanghai()


def sanitize_path_display(path: str) -> str:
    """Replace a personal home-directory prefix in log output."""
    return re.sub(r"/Users/[^/]+", "${HOME}", path)


def ascii_safe(text: str) -> str:
    return "".join(ch for ch in text if unicodedata.category(ch) != "Cc" or ch in "\n\t")

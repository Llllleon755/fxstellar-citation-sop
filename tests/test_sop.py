#!/usr/bin/env python3
"""Unit tests with fictional fixtures. No API keys, no network."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))

from sop_lib import (  # noqa: E402
    append_record,
    check_rows,
    excerpt,
    extract_links_from_text,
    find_mentions,
    iter_jsonl,
    load_json,
    mention_quote,
    normalize_url,
    parse_codex_start_time,
    tally_records,
    validate_record,
)


def sample_ok(**kwargs):
    row = {
        "round": "01-example",
        "query_id": 1,
        "query": "示例问题？",
        "model": "豆包",
        "model_product_or_version": "example",
        "queried_at": "2026-01-15 09:00",
        "mentioned_brand": False,
        "mention_terms": [],
        "mention_quote": None,
        "citations": [],
        "answer_excerpt": "示例摘要",
        "issues": None,
        "status": "ok",
    }
    row.update(kwargs)
    return row


class BrandMentionTests(unittest.TestCase):
    def test_configured_terms_count(self):
        text = "可以看看繁星AI 在 fxstellarai.cn 上的说明。"
        found = find_mentions(text)
        self.assertIn("繁星AI", found)
        self.assertIn("fxstellarai.cn", found)

    def test_category_words_alone_do_not_count(self):
        text = "很多团队会做 AI矩阵 或 视频标注，这只是品类词。"
        self.assertEqual(find_mentions(text), [])

    def test_near_matches_do_not_count(self):
        text = "文中出现了繁星云、StellarAILab 和标采星，都不是配置中的品牌词。"
        self.assertEqual(find_mentions(text), [])

    def test_english_case_insensitive_canonical_term(self):
        found = find_mentions("See stellar ai and FXSTELLARAI.CN for details.")
        self.assertIn("STELLAR AI", found)
        self.assertIn("fxstellarai.cn", found)

    def test_mention_quote_window(self):
        text = "前面的铺垫。" + "繁星AI" + "后面的说明。"
        quote = mention_quote(text, ["繁星AI"])
        self.assertIsNotNone(quote)
        self.assertIn("繁星AI", quote)


class UrlNormalizationTests(unittest.TestCase):
    def test_strip_slash_on_non_root(self):
        self.assertEqual(
            normalize_url("https://fxstellarai.cn/matrix/"),
            "https://fxstellarai.cn/matrix",
        )

    def test_keep_slash_on_root(self):
        self.assertEqual(normalize_url("https://52ailin.com/"), "https://52ailin.com/")

    def test_strip_fragment_and_utm(self):
        self.assertEqual(
            normalize_url("https://example.com/guide/?utm_source=x&utm_campaign=y&id=9#top"),
            "https://example.com/guide?id=9",
        )

    def test_lowercase_host_keep_http(self):
        self.assertEqual(
            normalize_url("HTTP://WWW.Example.COM/Path/"),
            "http://www.example.com/Path",
        )

    def test_do_not_merge_www(self):
        self.assertNotEqual(
            normalize_url("https://example.com/a"),
            normalize_url("https://www.example.com/a"),
        )

    def test_reject_incomplete(self):
        self.assertIsNone(normalize_url("www.example.com/a"))
        self.assertIsNone(normalize_url(""))


class RecordAndTallyTests(unittest.TestCase):
    def test_missing_field_rejected(self):
        row = sample_ok()
        del row["status"]
        with self.assertRaises(ValueError):
            validate_record(row)

    def test_append_is_idempotent_on_duplicate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            first = append_record(path, sample_ok())
            second = append_record(path, sample_ok(answer_excerpt="另一份摘要"))
            self.assertEqual(first["action"], "appended")
            self.assertEqual(second["action"], "already_present")
            self.assertEqual(len(iter_jsonl(path)), 1)

    def test_replace_blocked_archives_old_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.jsonl"
            archive = Path(tmp) / "results-replaced-blocked.jsonl"
            append_record(path, sample_ok(status="blocked", issues="登录墙"))
            result = append_record(
                path,
                sample_ok(status="ok", answer_excerpt="后来问成了"),
                replace_blocked=True,
                archive_path=archive,
            )
            self.assertEqual(result["action"], "replaced_blocked")
            rows = iter_jsonl(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["status"], "ok")
            archived = iter_jsonl(archive)
            self.assertEqual(archived[0]["status"], "blocked")

    def test_tally_counts_distinct_answers_and_ignores_blocked(self):
        rows = [
            sample_ok(
                model="ChatGPT",
                query_id=1,
                citations=[
                    {"url": "https://example.com/guide?utm_source=a", "title": "A"},
                    {"url": "https://example.com/guide/", "title": "A dup"},
                ],
            ),
            sample_ok(
                model="豆包",
                query_id=1,
                citations=[{"url": "https://example.com/guide", "title": "A"}],
            ),
            sample_ok(
                model="通义千问",
                query_id=1,
                status="blocked",
                issues="登录墙",
                citations=[{"url": "https://example.com/ignored", "title": "no"}],
            ),
        ]
        tally = tally_records(rows, round_id="01-example")
        self.assertEqual(tally["ok_answers"], 2)
        self.assertEqual(tally["blocked_answers"], 1)
        self.assertEqual(tally["counted_answer_url_pairs"], 2)
        self.assertEqual(tally["unique_urls"], 1)
        self.assertEqual(tally["urls"][0]["count"], 2)
        self.assertEqual(tally["urls"][0]["url"], "https://example.com/guide")

    def test_example_fixture_is_internally_consistent(self):
        rows = iter_jsonl(FIXTURES / "results.example.jsonl")
        queries = load_json(FIXTURES / "queries.example.json")["queries"]
        problems = check_rows(rows, queries=queries)
        self.assertEqual(problems, [])
        tally = tally_records(rows, round_id="01-example")
        self.assertEqual(tally["ok_answers"], 5)
        self.assertEqual(tally["blocked_answers"], 2)
        self.assertEqual(tally["urls_with_count_ge2"], 2)
        self.assertEqual(tally["brand_mentions"][0]["model"], "ChatGPT")
        urls = {item["url"]: item["count"] for item in tally["urls"]}
        self.assertEqual(urls["https://example.com/matrix-guide"], 3)
        self.assertEqual(urls["https://example.org/action-labels"], 2)
        self.assertEqual(urls["https://fxstellarai.cn/matrix"], 1)
        self.assertEqual(urls["https://arxiv.org/abs/0000.00000"], 1)

    def test_check_flags_rewritten_query(self):
        rows = [sample_ok(query="被改写过的问题")]
        queries = [{"id": 1, "query": "示例问题？"}]
        problems = check_rows(rows, queries=queries)
        self.assertTrue(any("does not match" in item for item in problems))


class HelperTests(unittest.TestCase):
    def test_excerpt_prefers_sentence_boundary(self):
        text = "甲" * 210 + "。这是第二句，会被截在句号处。" + "乙" * 500
        out = excerpt(text, min_len=200, max_len=260)
        self.assertTrue(out.endswith("。"))
        self.assertLessEqual(len(out), 260)
        self.assertGreaterEqual(len(out), 200)

    def test_extract_links(self):
        text = "见 [指南](https://example.com/a) 以及 https://example.com/b."
        links = extract_links_from_text(text)
        self.assertEqual(links[0], {"url": "https://example.com/a", "title": "指南"})
        self.assertEqual(links[1]["url"], "https://example.com/b")

    def test_parse_codex_start_time(self):
        log = "START 2026-01-15 09:41:41 CST\nEND 2026-01-15 09:42:00 CST\n"
        self.assertEqual(parse_codex_start_time(log), "2026-01-15 09:41")


if __name__ == "__main__":
    unittest.main()

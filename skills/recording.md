# 提问与落盘

详细步骤见 `templates/recording.example.md`。这里只强调容易写错的地方。

- 每个模型先用第 1 题试入口。能提问再逐条跑；不能提问就停这家，记 `status=blocked` 和原因。其他还能跑的模型继续，不要用猜测补齐停掉的那家。
- 每个模型的每条问题尽量用新对话，避免上一题的上下文串进来。
- 用中文原文提问。
- 不要用搜索引擎结果或自己的总结代替该模型的回答。
- `citations` 只记界面上可见的标题 + 完整 URL，或命令行最终回答正文里已经出现的链接。同一回答里重复的标题+URL 只留一条。
- 界面口称「参考 N 篇」但完整 URL 没有落盘时，`citations` 记空数组，并在 `issues` 写明，**不要回填、不要补搜**。
- 命令行代替 ChatGPT 网页时：只提取最终回答正文中的链接；没有链接就记空数组；在 `model_product_or_version` 写清实际 CLI 与模型名；在 `issues` 注明经授权用命令行代替 chatgpt.com。
- `queried_at` 用 Asia/Shanghai，格式如 `2026-01-15 09:00`。
- 原始回答另存 `raw/<model>/qXX.md` 或截图，但不代替 `results.jsonl`。
- 写入台账用 `scripts/append_result.py` 或 `save_dump.py` / `ingest_codex.py`，以便加锁和去重。

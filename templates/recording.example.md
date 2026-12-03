# 记录格式（示例轮次，虚构）

把本轮 Query **原文、逐条、分别**拿去问模型名单里的每一家。不要改写问题，不要在提问里补充品牌名或官网地址。不要用网页搜索结果代替模型回答。

Query 定稿见同目录 `queries.json` / `queries.md`。

## 本轮模型名单

以配置文件里的名单为准。下面是已在实际作业中跑过的 8 个入口（不是早期立项时的 ChatGPT 网页 / Perplexity / Gemini 三家名单）：

1. 豆包：浏览器打开 https://www.doubao.com/chat/
2. 通义千问：浏览器打开 https://www.tongyi.com/ 或实际对话页（按最终对话页记录）
3. Kimi：浏览器打开 https://www.kimi.com/ 或 https://kimi.moonshot.cn/
4. DeepSeek：浏览器打开 https://chat.deepseek.com/
5. 腾讯元宝：浏览器打开 https://yuanbao.tencent.com/
6. 文心一言：浏览器打开 https://yiyan.baidu.com/（若跳转，按实际对话页记录）
7. ChatGPT：仅在得到授权时，用本机已安装的命令行代替 chatgpt.com 网页；不要用该命令行代替其他模型。建议命令形态：`codex exec --skip-git-repo-check --ephemeral --sandbox read-only`。二进制路径用环境变量 `CODEX_BIN`，工作目录用 `CODEX_WORK_DIR`，不要把个人用户目录写进仓库。
8. Grok：浏览器打开 https://grok.com/ ；不要用其他助手对话顶替

`results.jsonl` 里 `model` 字段只准用：豆包 | 通义千问 | Kimi | DeepSeek | 腾讯元宝 | 文心一言 | ChatGPT | Grok。

ChatGPT 这一条请在 `model_product_or_version` 写清实际用的 CLI / 模型名；`issues` 可注明「经授权用命令行代替 chatgpt.com」。

## 执行要求

- 先对上述入口各试 1 条（用 query_id 1）。能提问再按 `queries.json` 逐条跑；某一家需要登录或无法提问，立刻停这家并记录原因。已能跑的不必因此全部停，但不要用猜测补齐停掉的那家。
- 不要为了提问去解验证码、代填密码或擅自注册。
- 每个模型、每个问题尽量用新对话，避免上下文串题。
- 用原文提问，不要改写。
- 如实记录模型展示的引用/来源链接；没有链接就写明「无引用链接」。命令行若无网页引用链接，照实记空数组，不要补搜或编造。`citations` 只记界面上可见的标题+URL，或命令行最终回答正文里出现的链接。界面口称「参考 N 篇」但没留下完整 URL 时，不要回填。
- 是否提及品牌：只在回答正文或引用里出现配置的品牌词时记为提到。只出现品类词而没有品牌 / 官网 / 公司名，不算提到。
- 不要编造回答、链接或提及结果。
- 如遇验证码、限额或中断，记录停在哪一条，已完成的部分先落盘。
- 对仍被挡住的入口，如需重试：开一次新会话再试，仍然不要登录。重试失败不要追加重复的 blocked 行；若原先 blocked 的题目后来问成了，用脚本的 `--replace-blocked` 把旧行归档后再写入 ok 行。

## 请写入的文件

1. `results.jsonl`：每条提问一行 JSON，字段为 `round`、`query_id`、`query` 原文、`model`、`model_product_or_version`、`queried_at`（Asia/Shanghai，如 2026-01-15 09:00）、`mentioned_brand`、`mention_terms`、`mention_quote`、`citations`（url+title）、`answer_excerpt`（200–600 字）、`issues`、`status`（`ok` 或 `blocked`）。
2. 原始回答另存 `raw/<model>/qXX.md` 或截图，不代替 jsonl。

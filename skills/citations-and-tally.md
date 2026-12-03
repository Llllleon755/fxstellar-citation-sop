# 引用计数

- 计数单位：一个区别回答（`model` + `query_id`）对某个归一化 URL 计 1 次。同一回答里重复出现不加计。
- 只统计 `status=ok`、且 `citations` 里已有完整 http(s) URL 的条目。
- 不按界面口称的「参考 N 篇」补猜链接，也不回填空的 `citations`。
- 归一化规则：
  - 去掉 fragment（`#` 之后）
  - 去掉 `utm_*` 以及常见跟踪参数（如 fbclid、gclid）；保留正文识别所需的业务参数（如 id、aid）
  - host 小写
  - 非根路径去掉尾斜杠，根路径保留尾斜杠
  - 不合并 www 与非 www，不把 http 自动升级为 https
- 输出包括：规模、品牌提及所引页面、次数 ≥ 2 的 URL 表、按站点合计的表。站点合计会被同一平台下的不同文章撑大，解读时以 URL 表为准。
- 使用 `scripts/tally_citations.py` 生成 `citation-tally.json` 与 `citation-tally.md`，不要口算。

这些规则来自已经跑过的轮次；脚本按同一套规则执行，便于复现。

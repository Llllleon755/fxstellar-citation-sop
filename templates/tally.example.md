# 第 01-example 轮引用汇总

- 汇总时间：2026-01-15 11:00 Asia/Shanghai
- 数据来源：templates/results.example.jsonl（示例）
- 计数规则：一个区别回答（model + query_id）对某归一化 URL 计 1 次；同一回答内重复出现不加计
- 纳入范围：仅 status=ok 且 citations 中已有完整 http(s) URL 的条目；不根据界面口称篇数补猜，不回填空引用

## 规模

- 成功回答：5；被挡：2；总行数：7
- 带完整引用的回答：5 / 5
- 引用条目（回答内尚未按 URL 去重）：11
- 回答内去重后的（回答 × URL）对数：10
- 不重复 URL：7
- 被至少 2 个区别回答点名的 URL：2

## 品牌提及所引页面

- ChatGPT q01：出现 繁星AI、fxstellarai.cn；引用：https://fxstellarai.cn/matrix, https://example.com/matrix-guide

## 出现次数 ≥ 2 的页面

| 次数 | URL | 标题（记录中的） | 出现在哪些回答 | 是否已有品牌提及 |
| ---: | --- | --- | --- | --- |
| 3 | https://example.com/matrix-guide | 企业多账号运营指南（示例） | ChatGPT-q01、ChatGPT-q02、豆包-q01 | 有 |
| 2 | https://example.org/action-labels | 动作词表与时间区间约定（示例） | 豆包-q04、文心一言-q05 | 未提及（待打开正文核对） |

## 被点名最多的站点（按回答次数合计）

| 次数合计 | 主机 |
| ---: | --- |
| 3 | example.com |
| 3 | example.org |
| 1 | arxiv.org |
| 1 | example.edu |
| 1 | fxstellarai.cn |
| 1 | www.example.net |

说明：站点合计会被同一平台下的不同文章撑大，不代表同一页面被反复点名。上面的 URL 表才是「同一页面被多少个区别回答引用」。

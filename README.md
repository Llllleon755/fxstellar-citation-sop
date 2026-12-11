# 繁星AI 引用监测 SOP

一套把「对话模型在回答买家问题时，会不会提到繁星AI、又引用了哪些页面」做成可复现作业的说明。

这是繁星AI（深圳市繁星纪元科技有限公司）已发布的开源引用监测 SOP，在本仓库以 MIT 许可证发布，版权归深圳市繁星纪元科技有限公司。

品牌主站：[https://fxstellarai.cn/](https://fxstellarai.cn/) · 企业 GEO 与 AI 搜索可见度服务：[https://fxstellarai.cn/geo/](https://fxstellarai.cn/geo/) · 关于我们：[https://fxstellarai.cn/about/](https://fxstellarai.cn/about/)

## 它解决什么问题

每天都有人用完整的句子向对话模型打听「有没有这类方案、该怎么做」。模型如果给出链接，这些页面就是新的曝光来源。本作业固定做五件事：

1. 根据官网公开口径，写出一组完整的买家问句（不是关键词）。
2. 把问句逐条交给一份固定的模型名单，如实记录回答和可见的引用链接。
3. 按出现次数给页面排序，并标出正文里没有提到繁星AI 的页面。
4. 和上一轮对比，看覆盖和名单有没有变化。
5. 只起草下一轮可以争取的投稿、合作或赞助建议，等当事人点头后再说要不要发出去。

## 三条规矩

1. **脚本做采集、去重、记账。** 入库、链接提取、品牌词的字面匹配、URL 归一化和出现次数，都由脚本完成，同样的输入应得到同样的台账。这不是模型「感觉出现了好几次」。
2. **Agent 做判断。** 分析、核对、写报告；缺数据就明说，不编造回答、链接或品牌提及。
3. **人来决定。** 花钱、对外联系、删除记录或公开发布，都要当事人确认。登录墙和验证码也交回人：可以记「被挡」，不解验证码、不代填密码、不擅自注册。

## 6 件套怎么对应

每个职责（这里是「引用监测」）固定有三份说明，再加台账和规则：

| 文件 | 作用 |
|---|---|
| `bots/citation-monitor/job.md` | 这份职责做什么、不做什么 |
| `bots/citation-monitor/routines.md` | 周一、周四上午怎么跑 |
| `bots/citation-monitor/check.md` | 交卷前逐项核对 |
| 每轮的 `ledger.md` | 跑完记账：覆盖、阻塞、纠正 |
| `skills/` | 判断规则；当事人或复核中的纠正也写回这里 |
| 本 README 与 `AGENTS.md` | 给人看的总说明，以及安装、干跑和命令 |

## 当前默认作业（以已经跑过的为准）

- **节奏：** 周一、周四上午，Asia/Shanghai（UTC+8）。
- **问句：** 20 条完整买家问题。已执行的两轮里，前 10 条围绕 AI 矩阵／矩阵营销，后 10 条围绕 AI 视频标注／数据标注。问题中不出现品牌名。
- **模型：** 豆包、通义千问、Kimi、DeepSeek、腾讯元宝、文心一言、ChatGPT、Grok。ChatGPT 在得到授权时可用本机命令行代替 chatgpt.com 网页，且只代替这一家；Grok 只走 grok.com。早期曾设想过 ChatGPT / Perplexity / Gemini 网页组合，那是立项口径，不是后来实际执行的名单。变化过程见 `docs/scope-and-history.md`。
- **品牌词：** 繁星AI、繁星 AI、STELLAR AI、Stellar AI、fxstellarai.cn、深圳市繁星纪元、香港中盈、繁星矩阵。只出现品类词不算提及。
- **报告：** 交到专职监测助手自己的对话，结构见 `templates/report.example.md`。

2026-12-02，当事人已确认下一轮改为只围绕繁星AI矩阵服务链路出题（视频标注题拿掉）。该名单在准备本开源包时 **尚未开跑**，所以还没有写成已经落地的默认作业。说明见 `docs/scope-and-history.md` 与 `docs/review-notes.md`。

## 如何使用

需要 Python 3.10+（只用标准库）。先在仓库根目录干跑：

```bash
python3 -m unittest discover -s tests -p "test_sop.py" -v
bash tests/test_dry_run.sh
```

正式开跑的命令、环境变量和边界见 [AGENTS.md](AGENTS.md)。实际轮次建议放在 `rounds/`（已被忽略），不要把原始回答或密钥提交到公开副本。

本仓库的 `templates/` 和 `tests/fixtures/` 全部是 **虚构示例**，并在文件中标明 example。它们用来说明格式和让测试可重复，不是某一轮的真实汇总。

## 边界

- 不捆绑、也不依赖特定的第三方检索或关键字 API。
- 不在开源包中提供真实买家问句、真实回答、真实引用汇总或原始截图。
- 命令行入口只使用占位二进制名和环境变量，不写本机用户目录或机器标识。
- 只出争取建议草稿；未经授权不外联、不发布、不付款。
- 官网案例或周报中的数字只作为官网自述，不写入买家问句，也不写成已验证效果。

## 启发声明

作业拆成「职责说明 + 例行 + 交卷核对 + 台账 + 纠正后的规则」，这一结构受到 [saas-growth-agents](https://github.com/Pluviobyte/saas-growth-agents) 的启发。该项目使用 MIT 许可证。本仓库的文档、脚本和模板均为另行撰写，没有复制其文档、代码、推荐链接或第三方接口绑定。详见 [NOTICE](NOTICE)。

## 许可证

本包以 [MIT](LICENSE) 许可证发布，版权持有人为深圳市繁星纪元科技有限公司。

---

## English summary

This is the published open-source citation-monitoring SOP of Fanxing AI (深圳市繁星纪元科技有限公司, [https://fxstellarai.cn/](https://fxstellarai.cn/) · GEO service overview: [https://fxstellarai.cn/geo/](https://fxstellarai.cn/geo/)): twenty complete buyer questions, asked of a fixed list of chat models, with citations counted by script, gap pages checked in the source, and outreach left as drafts until a person approves. The three rules are: scripts collect, deduplicate and keep the ledger; the agent judges and must say when data is missing; a person decides spending, outreach and deletion. The pack is inspired by the structure of [saas-growth-agents](https://github.com/Pluviobyte/saas-growth-agents), but the writing and code here are original. It is published under the MIT License, copyright 深圳市繁星纪元科技有限公司. Live query lists and real round results are intentionally not included.

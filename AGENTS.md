# 安装与运行说明

本仓库是一套可在本地复现的引用监测作业说明。默认不调用付费数据接口，也不捆绑任何第三方检索 API。Python 3.10+ 与标准库即可跑通脚本和测试。

## 1. 拿到仓库之后

```bash
cd fxstellar-citation-sop
python3 -m unittest discover -s tests -p "test_sop.py" -v
bash tests/test_dry_run.sh
```

干跑不会访问网络，也不会调用真实的命令行模型。它使用 `templates/` 与 `tests/fixtures/` 里标注为 example 的虚构数据。

## 2. 准备一轮正式监测（在你的工作副本里）

建议把实际轮次放在被 `.gitignore` 忽略的 `rounds/` 目录，避免把原始回答推进公开仓库。

```bash
python3 scripts/init_round.py --dir ./rounds/03 --round 03
```

然后：

1. 按 `skills/official-site-notes.md` 写当天官网笔记。
2. 按 `skills/query-design.md` 起草 20 条完整买家问句，经当事人确认后写入 `rounds/03/queries.json` 与 `queries.md`。
3. 如需改品牌词或模型名单，编辑该轮的 `config.json`，不要改到与已确认范围不一致。
4. 复制并按当轮实际情况修订 `RECORDING.md`。

不要把密钥、cookie、本机用户路径或机器标识写进这些文件。

## 3. 执行查询

浏览器入口由人（或经授权的本地浏览器助手）按 `RECORDING.md` 打开名单中的网址，逐条提问，把可见回答与引用保存为 dump JSON，再入库：

```bash
python3 scripts/save_dump.py \
  --dump /path/to/q01-dump.json \
  --results ./rounds/03/results.jsonl \
  --raw-root ./rounds/03/raw \
  --config ./rounds/03/config.json \
  --png /path/to/optional-screenshot.png
```

ChatGPT 在得到授权、可用本机命令行代替网页时：

```bash
export CODEX_BIN=codex          # 占位：改成你机器上的二进制名，不要把个人 home 目录提交进仓库
export CODEX_WORK_DIR=./rounds/03/raw/ChatGPT
python3 - <<'PY'
import json, pathlib
queries = json.loads(pathlib.Path("rounds/03/queries.json").read_text())["queries"]
pathlib.Path("rounds/03/queries-map.json").write_text(
    json.dumps({str(q["id"]): q["query"] for q in queries}, ensure_ascii=False, indent=2)
)
PY
bash scripts/run_codex_batch.sh \
  --queries ./rounds/03/queries-map.json \
  --work-dir "$CODEX_WORK_DIR" \
  --start 1 --end 20
# 先确认一条已经跑通，再逐条入库
python3 scripts/ingest_codex.py \
  --query-id 1 \
  --round 03 \
  --raw-dir "$CODEX_WORK_DIR" \
  --results ./rounds/03/results.jsonl \
  --config ./rounds/03/config.json \
  --model-product-or-version "请填写本轮实际 CLI 版本与模型名"
```

不确定命令行是否可用时，先加 `--dry-run`。它不会调用真实二进制。

遇到登录墙，记 `blocked` 并停止该入口，见 `skills/blocked-and-access.md`。若后来问成了：

```bash
python3 scripts/save_dump.py ... --replace-blocked
```

## 4. 汇总、核对、写报告

```bash
python3 scripts/tally_citations.py \
  --results ./rounds/03/results.jsonl \
  --out-json ./rounds/03/citation-tally.json \
  --out-md ./rounds/03/citation-tally.md \
  --round 03

python3 scripts/check_round.py \
  --results ./rounds/03/results.jsonl \
  --queries ./rounds/03/queries.json \
  --config ./rounds/03/config.json
```

随后按 `skills/gap-pages.md` 打开高频页，按 `templates/report.example.md` 写报告，按 `templates/ledger.example.md` 写台账，按 `bots/citation-monitor/check.md` 自检，再交到专职监测助手自己的对话。

争取建议只保留草稿。未经当事人确认，不要发邮件、不要发帖、不要付款。

## 5. 脚本一览

| 脚本 | 作用 |
|---|---|
| `scripts/sop_lib.py` | 品牌词匹配、URL 归一化、加锁写入、计数和校验的共用实现 |
| `scripts/append_result.py` | 向 `results.jsonl` 追加一行，拒绝默默覆盖 |
| `scripts/save_dump.py` | 把浏览器 dump 和可选截图存入 `raw/` 并入库 |
| `scripts/ingest_codex.py` | 从命令行输出提取链接与摘要并入库 |
| `scripts/run_codex_batch.sh` | 可选的命令行批次入口，支持 `--dry-run` |
| `scripts/tally_citations.py` | 生成引用汇总 JSON 与 Markdown |
| `scripts/check_round.py` | 检查字段、重复行和问句是否被改写 |
| `scripts/init_round.py` | 创建空的一轮目录 |

Agent 判断规则在 `skills/`，职责与例行在 `bots/citation-monitor/`。

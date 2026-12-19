# 标注集说明

本目录用于阶段 2/3 的合并抽样核对与可信度评测。**当前状态：200 条标注模板已生成，人工标注尚未完成。**

## 文件

| 文件 | 用途 | 状态 |
|---|---|---|
| `sample-200.csv` | 从当前 244 个版本族中抽取的 200 条主条目，`label` 为空 | 待人工填写 |
| `demo_silver_labels.csv` | 由 `scripts/make_labels.py` 依据公开元数据生成的银标准标签 | 仅用于验证评测脚本 |
| `../reports/evaluation-report.md` | 基于银标准标签的对比、消融与校准报告（自动生成） | 非人工结论 |
| `../reports/evaluation-results.json` | 同一次运行的机器可读结果 | 非人工结论 |

## CSV 字段

```
id,title,source,kind,published_at,summary_excerpt,label,notes,labeler
```

- `id`：版本族主条目 ID，可用于复核原始资源。
- `label`：`2=优质`、`1=一般`、`0=低质`。
- `notes`：标注理由，建议写“权威/过时/缺摘要/需登录”等。
- `labeler`：标注人姓名或代号。

## 三档定义（与 HANDBOOK 一致）

- **2 优质**：来源权威、信息完整、可直接获取，适合直接用于学习/科研。
- **1 一般**：可用，但时效、完整度或可得性至少有一项不足，需要自行核实。
- **0 低质/不推荐**：来源不明、信息严重缺失、明显过时或无法获取。

评分只衡量来源与内容形态，不要求标注者判断内容本身的学术正确性。遇到无法判断的材料，可先标记为 `1` 并在 `notes` 中写明原因。

## 推荐流程

1. 两名成员各自独立标注 100 条；同一行不要互相观看。
2. 交换结果，对分歧最大的 20 条做交叉复核并记录理由。
3. 如需量化一致性，可将标签转为三分类计算 Cohen's κ 或报告简单一致率；本项目验收以“合并正确数 / 200”和优质资料比例为主。
4. 将完成的人工文件另存为 `labels-human.csv`，不要覆盖模板。
5. 用人工文件重跑评测：

```powershell
cd backend
python scripts/evaluate.py --labels ../docs/label-set/labels-human.csv `
  --report ../docs/reports/evaluation-report.md `
  --json-out ../docs/reports/evaluation-results.json --calibrate
```

6. 如果校准权重与默认值不同，由项目负责人决定是否把结果写入 `backend/app/scoring/weights.json`，并在报告中记录修改前后的 P@10、有效查询数和标签分布。

## 银标准标签的边界

`demo_silver_labels.csv` 的标签由以下规则生成（日期基准为运行当天）：

- 权威赋值 ≥0.85、摘要 ≥80 字符、近三年、可直接获取全文且无需登录：标为 2；
- 权威赋值 ≥0.70、无需登录，且摘要 ≥40 字符或有全文：标为 1；
- 摘要 <20 字符且不能直接获取：标为 0；
- 其余标为 1。

这条规则与可信度评分共享“权威、时效、完整度、可得性”的部分信号，因此用它算出的 P@10 会偏高、区分度不足，只能证明“评测流水线可运行”，不能用来证明融合排序有效。正式报告必须用人工标签重做。

## 生成命令

```powershell
cd backend
python -m app.cli seed
python scripts/make_labels.py --count 200 --seed 42
```

换种子或增加快照后，模板内容会变化；如需保持复现性，请记录生成时的快照日期和 `--seed`。


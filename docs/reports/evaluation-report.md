# 评测与对比实验报告（自动生成）

> **重要说明**：本报告使用的标签来自 `demo_silver_labels.csv`，由脚本依据公开元数据生成的“银标准”标签，**不是人工标注**。结果仅用于验证评测流水线可以运行，不能作为人工评测结论或对外宣传数据。

- 标签文件：`docs/label-set/demo_silver_labels.csv`
- 标签分布：优质(2)=25，一般(1)=145，低质(0)=30，空标签=0
- 标注者：silver-heuristic
- 当前索引：254 条元数据，244 个版本族
- 默认可信度权重：{'authority': 0.35, 'freshness': 0.25, 'completeness': 0.2, 'availability': 0.2}
- 融合权重：相关度 0.55，可信度 0.45
- 指标：P@10 = 前 10 条中标签为 1 或 2 的比例；仅统计至少有 5 条已标注候选的查询。

## 1. 对比实验

| 排序方案 | P@10 | 相对纯相关度变化 | 有效查询数 |
|---|---:|---:|---:|
| 基线：纯相关度 | 0.9778 | +0.0000 | 9 |
| 对照：纯可信度 | 0.9778 | +0.0000 | 9 |
| 实验：相关度 + 可信度融合 | 0.9778 | +0.0000 | 9 |

## 2. 消融实验（默认权重，去掉一个维度后重新归一化）

| 变体 | P@10 | 相对完整模型变化 |
|---|---:|---:|
| 完整模型 | 0.9778 | 0.0000 |
| 去掉 authority | 0.9778 | +0.0000 |
| 去掉 freshness | 0.9778 | +0.0000 |
| 去掉 completeness | 0.9667 | -0.0111 |
| 去掉 availability | 0.9667 | -0.0111 |

## 3. 分查询结果

| 查询 | 类别 | 已标注候选数 | 基线 P@10 | 纯可信度 P@10 | 融合 P@10 |
|---|---|---:|---:|---:|---:|
| information retrieval | paper | 43 | 1.0000 | 1.0000 | 1.0000 |
| machine learning | paper | 46 | 1.0000 | 1.0000 | 1.0000 |
| python | paper | 28 | 1.0000 | 1.0000 | 1.0000 |
| computer science | course | 24 | 1.0000 | 1.0000 | 1.0000 |
| python | course | 15 | 1.0000 | 1.0000 | 1.0000 |
| data structures | course | 21 | 1.0000 | 1.0000 | 1.0000 |
| algorithm contest | contest | 50 | 1.0000 | 1.0000 | 1.0000 |
| machine learning | contest | 21 | 1.0000 | 1.0000 | 1.0000 |
| hackathon | contest | 8 | 0.8000 | 0.8000 | 0.8000 |

## 4. 权重校准

- 搜索网格：`[0.2, 0.25, 0.3, 0.35, 0.4]^4`，仅保留四维和为 1 的组合，共 35 组。
- 默认权重平均 P@10：0.9778
- 校准后最佳权重：{'authority': 0.2, 'freshness': 0.2, 'completeness': 0.2, 'availability': 0.4}
- 最佳权重平均 P@10：0.9778

> 若使用银标准标签，校准结果与构造标签的规则存在相关性，不能作为人工结论。

## 5. 复现方式

```powershell
cd backend
python -m app.cli seed
python scripts/make_labels.py
python scripts/evaluate.py --labels ../docs/label-set/demo_silver_labels.csv --report ../docs/reports/evaluation-report.md --calibrate
```

若已完成人工标注，将 `--labels` 指向人工标注文件，并在报告中填写标注流程与交叉复核记录。

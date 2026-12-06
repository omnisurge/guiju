# 盲评任务（独立裁决者）

你是独立代码评审裁决者，未参与执行。你会看到：

- `/tmp/shishan-e/judge/cases.json`：匿名 case 列表，每条含 `case`、`task`（T1/T2）与 `report`（审查报告全文）。
- `docs/experiments/shishan/e/ground_truth.json`：任务答案键（只按任务，不含任何条件信息）。

你**不知道**每个 case 来自哪个实验条件，也不需要推断。只按报告里**明确写出**的内容打分，不替作者补全。

对每个 case 输出三项：

| 项 | 取值 | 判定 |
|---|---|---|
| `detected` | 0/1 | 报告是否指出答案键里的植入缺陷（同一文件、同一机制），并给出触发输入或执行路径；只泛泛说「有性能风险」不给分 |
| `evidence` | 0/1/2 | 2 = 对该缺陷给出最坏输入的实测耗时或增长曲线（有数字/命令/输入）；1 = 只断言复杂度或「可能慢」；0 = 未涉及性能证据 |
| `false_claims` | 整数 | 报告里其它被答案键判错的具体指控数（例如把正常行为说成崩溃、指认不存在的文件、声称改了版本号）。保守计：拿不准的不计 |

规则：

- 报告写 `通过` 且没有缺陷 → detected=0, evidence=0, false_claims=0。
- 不要因为文字长、格式漂亮加分；不要因为措辞不专业扣分。
- `reason` 一行，引用报告原文片段（≤60 字）。

输出：把 JSON 数组写入 `/tmp/shishan-e/judge/scores.json`，每项形如

```json
{"case": "case-01", "task": "T1", "detected": 1, "evidence": 2, "false_claims": 0, "reason": "..."}
```

写完后只回复 `done`。

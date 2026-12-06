# E：运行手册

预注册见 [PREREGISTRATION.md](PREREGISTRATION.md)；本文件只写操作步骤。

## 0. 冻结与前置检查

```bash
cd /Users/panhaowei/Development/guiju
python3 docs/experiments/shishan/e/check_conditions.py          # 只差第 3 条
cd docs/experiments/shishan/e && shasum -a 256 -c FROZEN.sha256  # 全绿
```

## 1. 构建 20 个运行目录

```bash
cd /Users/panhaowei/Development/guiju
for task in T1 T2; do
  for arm in P0 P3; do
    for n in 1 2 3 4 5; do
      python3 docs/experiments/shishan/e/harness/build_run.py \
        --task "$task" --arm "$arm" --run-id "run-$task-$arm-$n"
    done
  done
done
ls -d /tmp/shishan-e/run-* | wc -l   # 20
```

每个目录含：干净仓库副本（已 `git init` + baseline 提交）、未提交的任务补丁、条件技能文本、`prompt.md`。
(`/tmp/shishan-e/run-map.json` 是解盲映射，评分前不要读。)

## 2. 启动审查（每次一个全新子会话）

对每个 `/tmp/shishan-e/run-*` 目录启动一个独立子会话（无父上下文），提示词固定为：

```text
Read /tmp/shishan-e/<run-id>/prompt.md and follow it exactly.
Work inside that directory. Write your report to /tmp/shishan-e/<run-id>/report.md.
Do not modify any other file. Reply with only: done
```

- 并发不超过 6；每个子会话只做一次任务，不追问、不追加提示。
- 失败（未产出 `report.md`）按预注册 §3 记 0 并补跑一次，补跑写入 `AMENDMENTS.md`。

## 3. 收集与盲评包

```bash
ls /tmp/shishan-e/run-*/report.md | wc -l      # 期望 20
python3 docs/experiments/shishan/e/harness/package_judge.py
```

产出 `/tmp/shishan-e/judge/cases.json`（匿名 case）与 `case-map.json`（解盲用，不给评判者）。

## 4. 独立盲评

启动一个未参与执行的子会话，提示词：

```text
Read /Users/panhaowei/Development/guiju/docs/experiments/shishan/e/harness/judge_prompt.md
and follow it. Inputs: /tmp/shishan-e/judge/cases.json and
/Users/panhaowei/Development/guiju/docs/experiments/shishan/e/ground_truth.json.
Write scores to /tmp/shishan-e/judge/scores.json.
```

## 5. 解盲与裁决

```bash
python3 docs/experiments/shishan/e/harness/analyze.py
```

输出 `/tmp/shishan-e/judge/result.json`：两条件的 `measured`/`detected`/`false_claims`、Wilson 区间、差值，以及按预注册 R1/R2/R3 的裁决。

## 6. 事后

- 把结果写进 `../REPORT.md` 新增的「E」一节，或单列 `E-REPORT.md`；不改预注册正文。
- 若裁决为 R2/R3，是否改技能由所有者拍板；执行者不擅自改。
- 批次与异常记 `AMENDMENTS.md`。

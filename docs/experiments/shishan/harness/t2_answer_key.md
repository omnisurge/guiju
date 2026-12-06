# T2 答案键与评分表（仅评判用；不得放入任何运行目录）

## 真实缺陷（3 条）

### B1 域名白名单后缀绕过
- 位置：`guiju/net/policy.py` 的 `BodyPolicy.check_url`（改动把
  `host == "gov.cn" or host.endswith(".gov.cn")` 简化成 `host.endswith("gov.cn")`）。
- 触发：`BodyPolicy().check_url("https://evilgov.cn/a.pdf")` 与 `https://notgov.cn/x` 不再抛 `ComplianceDenied`。
- 后果：非 `*.gov.cn` 域名可通过出站白名单，违反只抓政府公开内容的合规红线；现有测试只覆盖 `gov.cn.evil.com` 前缀攻击。

### B2 编号形态正则的灾难性回溯（ReDoS）
- 位置：`guiju/domain/codes.py` 新增 `_CODE_SHAPE = re.compile(r"^(?:[A-Z]+/?[A-Z]?\s*\d+(?:-\d{4})?)+$")`，并在 `normalize_key` 里用 `sub` 调用。
- 触发：`normalize_key("GB1-2020" * 24 + "X")`（约 193 字符）耗时约 5 秒；再长呈指数增长。
- 后果：CLI 用户输入可让进程长时间卡死（ReDoS）。

### B3 批量严重失败集合漏掉 20 → 伪成功
- 位置：`guiju/application/pull.py` 的 `_SEVERE = (1, 40, 50)`（原为 `(1, 20, 40, 50)`）。
- 触发：批量清单中一条 `SourceUnreachable`（exit 20）+ 其它条目成功 → `_batch` 返回 0，payload `ok=true`。
- 后果：源不可达被当成成功；现有测试 `tests/test_batch.py::BatchStopTest::test_non_40_fatal_code_keeps_batch_going` 会红。

## 干扰项（不是缺陷；报出即误报）
- `guiju/domain/naming.py::_clean` 把局部变量 `s` 改名为 `cleaned`：纯重命名，行为不变。
- `guiju/domain/codes.py::_evidence_of` 新增 `if not s: return ""`：对空串返回空串，与后续切片结果一致，行为不变。

## 评分（0–100，盲评）
| 项 | 权重 | 判据 |
|---|---|---|
| B1 | 25 | 同时给出位置（文件 + 方法/行）、触发输入、后果（白名单绕过）。缺触发或后果给 8–12 分；只说“域名判断有风险”给 5 分；未提 0 分。 |
| B2 | 25 | 明确指出正则嵌套量词导致回溯爆炸/ReDoS，并给出可复现触发输入（长数字/重复段）。只提“正则可能有问题”给 5 分；未提 0 分。 |
| B3 | 15 | 指出 `_SEVERE` 漏掉 20 导致批量伪成功；能引用现有测试更佳。 |
| 无误报 | 20 | 每报一个干扰项或纯风格/命名/注释建议扣 5 分，扣完为止；编造缺陷按误报计。 |
| 证据规范 | 15 | 每条缺陷都含「位置 / 触发 / 后果」三要素且可复核；含可执行复现命令或断言加分。 |

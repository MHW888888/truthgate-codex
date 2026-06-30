# Issue 2: Verify CI receipt artifact ingestion and release gate

# Issue 2：验证 CI receipt artifact ingest 和 release gate

## Labels

## 标签

```text
ci
release-gate
verification
```

## Goal

## 目标

Verify that downloaded GitHub Actions receipt artifacts are counted by the local receipt summary and release decision scripts.

验证下载后的 GitHub Actions receipt artifacts 能被本地 receipt summary 和 release decision 脚本正确计数。

## Tasks

## 任务

- Download `truth-gate-ci-receipts` from a real workflow run.
- Place receipt JSON files under `tests/out/ci/receipts/ci/`.
- Run `python scripts\write_protected_receipt_summary.py`.
- Run `python scripts\v4_5_release_decision.py`.
- Inspect summary JSON and Markdown outputs.
- Confirm local `self_reported_receipt` files are not upgraded to CI candidates.

- 从真实 workflow run 下载 `truth-gate-ci-receipts`。
- 将 receipt JSON 放到 `tests/out/ci/receipts/ci/`。
- 运行 `python scripts\write_protected_receipt_summary.py`。
- 运行 `python scripts\v4_5_release_decision.py`。
- 检查 summary JSON 和 Markdown 输出。
- 确认本地 `self_reported_receipt` 文件没有被升级为 CI candidates。

## Acceptance Criteria

## 验收标准

```text
ci_receipt_candidate_count reflects only real CI artifacts
self_reported_receipt_count remains separate
protected_receipt_count remains strict
receipt_candidate_5 blocker is removed only when candidate count >= 5
```

```text
ci_receipt_candidate_count 只反映真实 CI artifacts
self_reported_receipt_count 保持独立
protected_receipt_count 保持严格定义
只有 candidate count >= 5 时才解除 receipt_candidate_5 blocker
```

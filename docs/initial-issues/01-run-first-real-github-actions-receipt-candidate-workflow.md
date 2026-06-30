# Issue 1: Run first real GitHub Actions receipt candidate workflow

# Issue 1：运行第一次真实 GitHub Actions receipt candidate workflow

## Labels

## 标签

```text
ci
release-blocker
evidence-boundary
```

## Goal

## 目标

Run the real `truth-gate.yml` workflow in GitHub Actions and produce the first `truth-gate-ci-receipts` artifact.

在 GitHub Actions 中运行真实 `truth-gate.yml` workflow，并生成第一个 `truth-gate-ci-receipts` artifact。

## Background

## 背景

TruthGate Codex is currently CI-ready, but no real GitHub Actions artifact has been observed. Local receipts must not count as CI receipt candidates.

TruthGate Codex 当前已 CI-ready，但尚未观察到真实 GitHub Actions artifact。本地 receipts 不得计入 CI receipt candidates。

## Tasks

## 任务

- Push the repository to GitHub.
- Confirm `workflow_dispatch` is enabled.
- Trigger `.github/workflows/truth-gate.yml`.
- Confirm the workflow uploads an artifact named `truth-gate-ci-receipts`.
- Download the artifact and place receipt JSON files under `tests/out/ci/receipts/ci/`.
- Run `python scripts\write_protected_receipt_summary.py`.
- Run `python scripts\v4_5_release_decision.py`.

- 将仓库推送到 GitHub。
- 确认已启用 `workflow_dispatch`。
- 触发 `.github/workflows/truth-gate.yml`。
- 确认 workflow 上传名为 `truth-gate-ci-receipts` 的 artifact。
- 下载 artifact，并将 receipt JSON 放入 `tests/out/ci/receipts/ci/`。
- 运行 `python scripts\write_protected_receipt_summary.py`。
- 运行 `python scripts\v4_5_release_decision.py`。

## Acceptance Criteria

## 验收标准

```text
ci_receipt_candidate_count >= 5
protected_receipt_count = 0 unless a stronger boundary is actually present
decision may become promote_to_v4_5_beta_candidate only if all other gates pass
```

```text
ci_receipt_candidate_count >= 5
除非确实存在更强边界，否则 protected_receipt_count = 0
只有所有其他 gate 也通过时，decision 才可以变为 promote_to_v4_5_beta_candidate
```

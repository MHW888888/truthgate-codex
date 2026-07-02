# Historical Local Launch Status

# 历史本地发布状态

This file records the pre-public alpha handoff state. It is superseded by the current public release state in `README.md` and `docs/roadmap.md`.

本文档记录公开发布前的 alpha 交接状态。当前公开发布状态以 `README.md` 和 `docs/roadmap.md` 为准。

## Current Label

## 当前标签

```text
TruthGate Codex v0.4.5-alpha
Productized alpha
CI-ready
CI evidence pending
```

```text
TruthGate Codex v0.4.5-alpha
产品化 alpha
CI-ready
CI 证据待生成
```

## Completed Locally

## 本地已完成

- README and public positioning.
- Release notes for `v0.4.5-alpha`.
- Soft-launch copy in English and Chinese.
- GitHub repository setup guide.
- Five initial issue drafts.
- GitHub Actions workflow path for CI receipt candidates.
- Local validation and compile checks.

- README 和公开定位。
- `v0.4.5-alpha` release notes。
- 英文和中文 soft-launch 文案。
- GitHub 仓库设置指南。
- 5 个初始 issue 草案。
- CI receipt candidate 的 GitHub Actions workflow 路径。
- 本地校验和编译检查。

## Still External

## 仍需外部完成

- Public GitHub repository creation.
- Git remote setup.
- Push to GitHub.
- GitHub release publishing.
- GitHub issue creation.
- Real GitHub Actions run.
- Downloaded `truth-gate-ci-receipts` artifact.
- `ci_receipt_candidate_count >= 5`.

- 创建公开 GitHub 仓库。
- 配置 git remote。
- 推送到 GitHub。
- 发布 GitHub release。
- 创建 GitHub issues。
- 真实 GitHub Actions run。
- 下载 `truth-gate-ci-receipts` artifact。
- `ci_receipt_candidate_count >= 5`。

## Release Decision

## 发布决策

Current local release decision must remain:

当前本地 release decision 必须保持：

```text
keep_v4_4_productized_alpha
```

Reason:

原因：

```text
ci_receipt_candidate_count = 0
protected_receipt_count = 0
```

## Git Packaging Note

## Git 打包说明

`tests/out/` is intentionally ignored in git because it contains generated reports, local receipts, downloaded artifacts, and long Windows paths. Durable release-facing status belongs in `docs/`; CI evidence belongs in GitHub Actions artifacts.

`tests/out/` 被有意排除在 git 之外，因为其中包含生成报告、本地 receipts、下载 artifacts 和 Windows 长路径。长期保留的发布状态应放在 `docs/`；CI 证据应放在 GitHub Actions artifacts 中。

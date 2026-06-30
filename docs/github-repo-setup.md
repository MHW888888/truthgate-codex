# GitHub Repo Setup

# GitHub 仓库设置

This document is a handoff checklist for publishing **TruthGate Codex** as a public alpha. It does not claim that the GitHub repository, release, issues, or CI receipts already exist.

本文档是将 **TruthGate Codex** 发布为公开 alpha 的交接清单。它不声称 GitHub 仓库、release、issues 或 CI receipts 已经存在。

## Repository

## 仓库

Recommended repository name:

推荐仓库名：

```text
truthgate-codex
```

Public project name:

公开项目名：

```text
TruthGate Codex
```

Description:

描述：

```text
Evidence-bound output firewall for Codex agents.
```

Unofficial disclaimer:

非官方声明：

```text
Unofficial project. Not affiliated with OpenAI.
```

## Topics

## Topics

Recommended full topic set:

推荐完整 topics：

```text
codex
codex-skill
ai-agent
agent-verification
guardrails
hallucination-detection
github-actions
audit
software-engineering
```

Compact topic set:

精简 topics：

```text
codex-skill
agent-verification
guardrails
github-actions
audit
```

## First Tag

## 第一个标签

Recommended tag:

推荐 tag：

```text
v0.4.5-alpha
```

Release title:

Release 标题：

```text
TruthGate Codex v0.4.5-alpha - productized alpha, CI-ready
```

Current status:

当前状态：

```text
Productized alpha, CI-ready, CI evidence pending.
```

Do not use these labels yet:

暂时不要使用这些标签：

```text
beta
stable
production-ready
unforgeable audit
hallucination eliminator
```

## Local-To-GitHub Path

## 从本地到 GitHub 的路径

Run these only inside a real Git repository with a configured remote:

以下命令只应在真实 git 仓库且已配置 remote 后运行：

```powershell
git status
git add .
git commit -m "Release TruthGate Codex v0.4.5-alpha"
git tag v0.4.5-alpha
git push origin <branch>
git push origin v0.4.5-alpha
```

If GitHub CLI is available, create a draft release from `docs/release-notes/v0.4.5-alpha.md`:

如果可用 GitHub CLI，可以使用 `docs/release-notes/v0.4.5-alpha.md` 创建 draft release：

```powershell
gh release create v0.4.5-alpha --draft --title "TruthGate Codex v0.4.5-alpha - productized alpha, CI-ready" --notes-file docs/release-notes/v0.4.5-alpha.md
```

If GitHub CLI is not available, create the release manually in the GitHub web UI.

如果 GitHub CLI 不可用，请在 GitHub 网页界面手动创建 release。

## CI Evidence Boundary

## CI 证据边界

After the repository is public or otherwise available to GitHub Actions, run the workflow:

仓库公开或可被 GitHub Actions 运行后，触发 workflow：

```powershell
gh workflow run truth-gate.yml --ref <branch>
gh run list --workflow truth-gate.yml --limit 5
gh run watch <run-id>
gh run download <run-id> --name truth-gate-ci-receipts --dir tests/out/ci/downloaded
```

Then place the downloaded receipt JSON files under:

然后将下载的 receipt JSON 放入：

```text
tests/out/ci/receipts/ci/
```

Recompute the receipt summary and release decision:

重新生成 receipt summary 和 release decision：

```powershell
python scripts\write_protected_receipt_summary.py
python scripts\v4_5_release_decision.py
```

Expected beta-candidate threshold:

预期 beta-candidate 门槛：

```text
ci_receipt_candidate_count >= 5
protected_receipt_count = 0 disclosed
```

Until real GitHub Actions artifacts are downloaded and counted, the release decision must remain alpha.

在真实 GitHub Actions artifacts 下载并计数之前，release decision 必须保持 alpha。

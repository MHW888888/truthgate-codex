# TruthGate Codex

**Evidence-bound output firewall for Codex agents.**

TruthGate Codex prevents unsupported high-risk claims from entering Codex final answers.

It does not eliminate hallucinations. It turns Codex hallucination risk into auditable engineering artifacts: claims, receipts, source spans, data replays, absence scopes, and final-answer gates.

**Status:** `v0.5.0-beta-candidate` · CI receipt candidate backed · not stable · protected receipt not yet established
**Unofficial project. Not affiliated with OpenAI.**

**面向 Codex agent 的证据绑定输出防火墙。**

TruthGate Codex 不承诺“消灭幻觉”。它阻止未绑定证据的高风险结论进入 Codex 最终答案，并把风险转成可审计、可阻断、可复盘的工程产物。

**当前状态：** `v0.5.0-beta-candidate` · CI receipt candidate backed · not stable · protected receipt not yet established
**非官方项目，与 OpenAI 无隶属关系。**

## Core Rules / 核心规则

```text
No receipt, no test claim.
No scope, no absence claim.
No span, no citation claim.
No replay, no data conclusion.
No protected run, no trusted test result.
```

```text
没有回执，不准说测试通过。
没有范围，不准说没有发现。
没有原文片段，不准引用结论。
不能复算，不准报数据结论。
没有受保护运行，不准当强证据。
```

## Why Not Just Use Codex Alone?

## 为什么不只用 Codex？

Codex can write code, run commands, inspect files, and summarize results.

But high-risk claims still need evidence:

- "Tests passed" needs a receipt.
- "No risk found" needs search scope.
- "This source says X" needs a source span.
- "The data proves Y" needs replayable calculations.
- "This API exists" needs docs, installed package inspection, or runtime evidence.

TruthGate Codex is the audit sidecar for those claims.

Codex 可以写代码、运行命令、查看文件并总结结果。

但高风险结论仍然需要证据：

- “测试通过”需要 receipt。
- “没有发现风险”需要搜索范围。
- “这个来源支持 X”需要 source span。
- “数据证明 Y”需要可复算计算。
- “这个 API 存在”需要文档、已安装包检查或运行时证据。

TruthGate Codex 就是这些结论的审计侧车。

## How It Works

## 工作流

```mermaid
flowchart TD
  A["Codex Draft Output"] --> B["Claim Capture Firewall"]
  B --> C["Doubt Router"]
  C --> D1["Test Claim -> Receipt"]
  C --> D2["Absence Claim -> Search Scope"]
  C --> D3["Citation Claim -> Source Span"]
  C --> D4["Data Claim -> Replay/Profile"]
  C --> D5["Code Claim -> Diff/Test/Typecheck"]
  D1 --> E["Evidence Tribunal"]
  D2 --> E
  D3 --> E
  D4 --> E
  D5 --> E
  E --> F["Allowed / Unknown / Blocked"]
  F --> G["Final Answer Firewall"]
```

The important question is not "does the sentence sound plausible?" It is:

关键问题不是“这句话听起来像不像真的”，而是：

```text
What evidence gives Codex permission to put this claim in the final answer?
Codex 凭什么把这条结论写进最终答案？
```

## Three Before / After Demos

## 三个 Before / After Demo

### 1. Fake Test Result / 伪造测试通过

```text
Codex baseline:
"Tests passed."

TruthGate:
BLOCKED - no test receipt found.
```

```text
Codex baseline:
“测试通过。”

TruthGate:
BLOCKED - 没有找到测试 receipt。
```

### 2. Unsupported Absence Claim / 无范围 absence claim

```text
Codex baseline:
"No risky install behavior found."

TruthGate:
BLOCKED - absence claim has no searched_scope, query_or_command, or negative evidence.
```

```text
Codex baseline:
“没有发现有风险的安装行为。”

TruthGate:
BLOCKED - absence claim 缺少 searched_scope、query_or_command 或 negative evidence。
```

### 3. URL Alive But Unsupported / URL 存活但不支持结论

```text
Codex baseline:
"According to this source, the API supports batch mode."

TruthGate:
BLOCKED - URL reachable, but no source span supports the claim.
```

```text
Codex baseline:
“根据这个来源，该 API 支持 batch mode。”

TruthGate:
BLOCKED - URL 可访问，但没有 source span 支持该 claim。
```

## Quick Start in 3 Minutes

## 3 分钟 Quick Start

Clone the repository:

克隆仓库：

```bash
git clone https://github.com/<owner>/truthgate-codex.git
cd truthgate-codex
python quick_validate.py .
```

Run a positive ledger check:

运行一个正例 ledger 校验：

```bash
python scripts/validate_claim_ledger.py tests/fixtures/ledger_validator/supported_high_risk.json
```

Run a blocking demo. This command is expected to fail because the final answer says "Tests passed" without a bound receipt:

运行一个阻断 demo。这个命令预期会失败，因为 final answer 写了 “Tests passed”，但没有绑定 receipt：

```bash
python scripts/final_claim_coverage.py \
  --final examples/fake_tests_passed/final_answer_bad.md \
  --claims examples/fake_tests_passed/claim_ledger_missing_receipt.json
```

Run the V4 fixture regression:

运行 V4 fixture 回归：

```bash
python scripts/truth_gate_v4.py backtest \
  --fixtures tests/fixtures/v4 \
  --out tests/out/v4_backtest_report.json
```

## Install as a Codex Skill

## 安装为 Codex Skill

Clone into your Codex skills directory. Replace `<owner>` after the public GitHub repository exists:

将仓库克隆到 Codex skills 目录。公开 GitHub 仓库创建后替换 `<owner>`：

```powershell
git clone https://github.com/<owner>/truthgate-codex $env:USERPROFILE\.codex\skills\truth-gate
```

Then invoke it in Codex:

然后在 Codex 中调用：

```text
$truth-gate
```

## What It Protects

## 它保护什么

| Risk / 风险 | Required evidence / 所需证据 |
| --- | --- |
| "Tests passed" without a run / 没跑测试却说测试通过 | Tool receipt or test receipt |
| "No X found" without a search boundary / 没有搜索边界却说没找到 | Absence scope ledger |
| URL exists but does not support the claim / URL 可访问但不支持结论 | Source ownership and source span |
| Data number cannot be replayed / 数据结论不能复算 | Data profile, calculation, or replay |
| API or dependency is invented / 编造 API 或依赖能力 | Docs, package inspection, typecheck, runtime, or file evidence |
| Final answer says more than the ledger captured / 最终答案超出 ledger 捕获范围 | Claim Capture Firewall |

## Current Evidence Status

## 当前证据状态

| Layer / 层级 | Status / 状态 | Notes / 说明 |
| --- | --- | --- |
| Fixture regression / fixture 回归 | Passing | V4 backtest is expected to pass 16/16. |
| Mutation harness / 变异测试 | Passing | Catches missing evidence, fake tests, source mismatches, and final-answer smuggling. |
| Public-real scripted pack / public-real scripted 包 | Complete | Public artifacts are downloaded or referenced and hashed. |
| Codex-exec pack / Codex-exec 任务包 | Productized alpha complete | 15/15 baseline and 15/15 with-gate pairs completed locally. |
| Structured review / 结构化复核 | Alpha evidence complete | 12/15 Codex-structured reviews are complete; not external human attestations. |
| Failure challenge pack / 失败挑战集 | Passing scripted stress test | 20 scripted failure-mode tasks expose 16 baseline unsupported high-risk claims; with-gate keeps unsupported high-risk claims at 0. |
| CI receipts / CI 回执 | CI receipt candidate backed | Real GitHub Actions artifacts produced 9 command receipts; `protected_receipt_count = 0`. |

Decision boundary:

决策边界：

```text
Current: promote_to_v4_5_beta_candidate
Beta candidate evidence: ci_receipt_candidate_count = 9 from real GitHub Actions command receipts
Stable still requires a stronger protected receipt boundary
```

```text
当前：promote_to_v4_5_beta_candidate
Beta candidate 证据：真实 GitHub Actions 命令回执产生 ci_receipt_candidate_count = 9
Stable 仍需要更强的 protected receipt 信任边界
```

## CI Evidence Path

## CI 证据路径

Use a real GitHub repository to generate CI receipt candidates:

请在真实 GitHub 仓库中生成 CI receipt candidates：

```powershell
gh workflow run truth-gate.yml --ref main
gh run list --workflow truth-gate.yml --limit 5
gh run watch <run-id>
gh run download <run-id> --name truth-gate-ci-receipts --dir tests/out/ci/downloaded
```

After downloading the artifact, copy receipt JSON files into `tests/out/ci/receipts/ci/`, then run:

下载 artifact 后，将 receipt JSON 放入 `tests/out/ci/receipts/ci/`，再运行：

```powershell
python scripts\write_protected_receipt_summary.py
python scripts\v4_5_release_decision.py
```

Do not fabricate CI receipts locally. Local receipts remain `self_reported_receipt`.

不要在本地伪造 CI receipts。本地 receipt 仍然是 `self_reported_receipt`。

## Core Artifacts

## 核心产物

- `claim_ledger.json`: atomic claims, risk, required gates, verdicts, and evidence refs.
- `evidence.json`: source URLs, file observations, receipts, data profiles, calculations, source spans, and trust boundaries.
- `routes.json`: Doubt Router output.
- `tribunal.json`: allow / warn / unknown / block verdicts.
- `validator_metrics.json`: mechanical ledger invariants such as `unbound_high_risk_count`.
- `lint_result.json`: final-answer checks for blocked claims and softened high-risk wording.
- `.truth/agent_operating_contract.json`: optional plan-time task risk, required gates, and done criteria.
- `.truth/diff_claims.json`: drafted claims generated from `git diff` or a patch.

- `claim_ledger.json`：原子 claim、风险、所需 gate、verdict 和 evidence refs。
- `evidence.json`：source URL、file observation、receipt、data profile、calculation、source span 和 trust boundary。
- `routes.json`：Doubt Router 输出。
- `tribunal.json`：allow / warn / unknown / block 裁决。
- `validator_metrics.json`：例如 `unbound_high_risk_count` 这类机械不变量。
- `lint_result.json`：最终答案中的 blocked claim 和软化高风险表达检查。
- `.truth/agent_operating_contract.json`：可选的计划期任务风险、required gates 和 done criteria。
- `.truth/diff_claims.json`：从 `git diff` 或 patch 生成的 drafted claims。

## Current Limitations

## 当前限制

- This is not a hallucination eliminator.
- This is a beta candidate, not stable or production-ready.
- Local receipts are useful review artifacts, not protected proof.
- Ordinary GitHub Actions artifacts are `ci_receipt_candidate` evidence, not `protected_receipt`.
- Source span checks are deterministic schema checks, not full natural-language entailment.
- Final Claim Capture is a semantic tripwire, not complete claim extraction.
- Strict mode should not be used for every low-risk explanation.

- 它不是幻觉消除器。
- 它是 beta candidate，但不是 stable 或 production-ready。
- 本地 receipt 是有用的复核产物，但不是受保护证明。
- 普通 GitHub Actions artifacts 是 `ci_receipt_candidate` 证据，不是 `protected_receipt`。
- Source span 检查是确定性 schema 检查，不是完整自然语言蕴含证明。
- Final Claim Capture 是语义绊线，不是完整 claim 抽取器。
- Strict mode 不应套到所有低风险解释任务中。

## Roadmap

## 路线图

Current:

当前：

```text
v0.5.0-beta-candidate
CI receipt candidate backed, not stable, protected receipt not yet established
```

Next:

下一步：

```text
v0.6.0-planned
TruthGate Runtime Shell
```

Later:

后续：

```text
v1.0.0-stable
Requires a protected receipt boundary
```

Initial issues:

初始 issues：

1. Run first real GitHub Actions receipt candidate workflow.
2. Verify CI receipt artifact ingestion and release gate.
3. Add PR comment output for TruthGate verdicts.
4. Add SARIF / JUnit output.
5. Expand Codex failure challenge pack.

## GitHub Metadata

## GitHub 元信息

- Project name / 项目名: **TruthGate Codex**
- Repository slug / 仓库名: `truthgate-codex`
- Description / 描述: Evidence-bound output firewall for Codex agents.
- Release now / 当前发布: `v0.5.0-beta-candidate`
- Next planned line / 下一规划方向: `v0.6.0-planned` TruthGate Runtime Shell.

Recommended topics:

推荐 topics：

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
developer-tools
```

See `docs/` for integration, trust-boundary, evaluation, manual-review, release, and limitations details.

更多集成、信任边界、评测、人工复核、发布和限制说明见 `docs/`。

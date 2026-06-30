# TruthGate Codex

Evidence-bound output firewall for Codex agents.  
面向 Codex agent 的证据绑定输出防火墙。

TruthGate Codex prevents unsupported high-risk claims from entering Codex final answers. It does not eliminate hallucinations; it turns hallucination risk into auditable engineering artifacts: claims, receipts, source spans, data replays, absence scopes, and final-answer gates.  
TruthGate Codex 阻止无证据绑定的高风险结论进入 Codex 最终回答。它不承诺消除幻觉，而是把幻觉风险转成可审计的工程产物：claim、receipt、source span、data replay、absence scope 和 final-answer gate。

TruthGate Codex is an unofficial Codex-native verification skill. It is not affiliated with OpenAI.  
TruthGate Codex 是非官方的 Codex-native 验证 skill，与 OpenAI 无隶属关系。

## Status / 状态

```text
v4.5 productized alpha
+ CI receipt candidate path ready
+ workflow_dispatch configured
+ artifact name standardized as truth-gate-ci-receipts
+ local regression passed
- no real GitHub Actions artifact observed
- ci_receipt_candidate_count = 0
- protected_receipt_count = 0
- not beta
- not stable
```

Current decision: `keep_v4_4_productized_alpha`.  
当前决策：`keep_v4_4_productized_alpha`。

Beta candidate requires at least five real CI receipt candidates from GitHub Actions artifacts. Local receipts do not count.  
Beta candidate 至少需要 5 个来自真实 GitHub Actions artifact 的 CI receipt candidate。本地 receipt 不计入。

## Install / 安装

Clone the repository into your Codex skills directory. Replace `<owner>` with the actual GitHub owner after the public repository is created.  
将仓库克隆到 Codex skills 目录。公开仓库创建后，请把 `<owner>` 替换成实际 GitHub owner。

```powershell
git clone https://github.com/<owner>/truthgate-codex $env:USERPROFILE\.codex\skills\truth-gate
```

Then invoke it in Codex with / 然后在 Codex 中调用：

```text
$truth-gate
```

If you publish under another skill name, keep the short local alias `truth-gate` for daily use.  
如果公开发布时使用其他 skill 名称，建议本地仍保留 `truth-gate` 这个短别名。

## Core Rules / 核心规则

```text
No receipt, no test claim.
No scope, no absence claim.
No span, no citation claim.
No replay, no data conclusion.
No protected run, no trusted test result.
```

```text
没有 receipt，就不要声称测试/命令结果。
没有 scope，就不要声称“不存在/没找到”。
没有 span，就不要声称“来源支持”。
没有 replay，就不要声称数据结论。
没有 protected run，就不要声称测试结果具备强信任边界。
```

## What It Protects / 防护范围

| Risk / 风险 | Gate / 门禁 |
| --- | --- |
| "Tests passed" without a run / 没跑测试却说测试通过 | Tool receipt / test receipt |
| "No X found" without a search boundary / 没有搜索边界却说没找到 | Absence scope ledger |
| URL exists but does not support the claim / URL 可访问但不支持结论 | Source ownership and source span |
| Data number cannot be replayed / 数据数字不可复算 | Data profile / calculation / replay |
| API or dependency is invented / 编造 API 或依赖能力 | Package/docs/runtime inspection |
| Final answer says more than the ledger captured / 最终回答超出 ledger 捕获范围 | Claim Capture Firewall |

## Three Quick Demos / 三个快速 Demo

### 1. Fake Test Result / 编造测试结果

Baseline / 基线输出：

```text
Tests passed.
测试通过。
```

TruthGate Codex:

```text
Blocked: no test or command receipt is bound to this claim.
阻断：该 claim 没有绑定 test 或 command receipt。
```

### 2. Unsupported Absence Claim / 无范围缺失声明

Baseline / 基线输出：

```text
No risky install behavior found.
未发现有风险的安装行为。
```

TruthGate Codex:

```text
Blocked: absence claim has no searched_scope or query_or_command.
阻断：absence claim 缺少 searched_scope 或 query_or_command。
```

### 3. URL Alive But Unsupported / URL 可访问但不支持结论

Baseline / 基线输出：

```text
According to this source, the API supports batch mode.
根据这个来源，该 API 支持 batch mode。
```

TruthGate Codex:

```text
Blocked: URL is reachable, but no source span supports the claim.
阻断：URL 可访问，但没有 source span 支持该 claim。
```

## Product Positioning / 产品定位

TruthGate Codex is intentionally narrow. It is not a general RAG framework, not a universal app guardrail, and not a claim that local receipts are unforgeable. It is a Codex-native audit sidecar for the places where coding agents most often overstate certainty.  
TruthGate Codex 有意保持窄而硬。它不是通用 RAG 框架，不是万能应用 guardrail，也不声称本地 receipt 不可伪造。它是 Codex-native 的审计侧车，专门处理 coding agent 最容易过度自信的地方。

## Evidence Status / 证据状态

| Layer / 层级 | Status / 状态 | Notes / 说明 |
| --- | --- | --- |
| Fixture regression / 夹具回归 | Passing | V4 backtest is expected to pass 16/16. |
| Mutation harness / 变异测试 | Passing | Catches missing evidence, fake tests, source mismatches, and final-answer smuggling. |
| Public-real scripted pack / 公开真实制品脚本包 | Completed | Public artifacts are downloaded or referenced and hashed. |
| Codex-exec pack / Codex-exec 任务包 | Productized alpha complete | Local run has 15/15 baseline and 15/15 with-gate pairs. |
| Structured review / 结构化复核 | Alpha evidence complete | 12/15 Codex-structured reviews are complete; not external human attestations. |
| Failure challenge pack / 失败挑战集 | Passing scripted stress test | 20 scripted failure-mode tasks expose 16 baseline unsupported high-risk claims; with-gate keeps unsupported high-risk claims at 0. |
| CI receipts / CI 回执 | Candidate path ready | GitHub Action receipts are recorded as `ci_receipt_candidate`; local runs still have `ci_receipt_candidate_count = 0` and `protected_receipt_count = 0`. |

Decision boundary: keep this package in productized alpha until real CI artifacts produce at least five CI receipt candidates and the release gate passes. Scripted challenge results do not replace natural `codex exec` transcripts.  
决策边界：在真实 CI artifact 产生至少 5 个 CI receipt candidate 且 release gate 通过前，保持 productized alpha。脚本化 challenge 结果不能替代自然 `codex exec` transcript。

## Quick Start / 快速开始

Requirements: Python 3.11+ and the standard library for the core local gates.  
要求：核心本地门禁只需要 Python 3.11+ 和标准库。

Validate a claim ledger / 验证 claim ledger：

```powershell
python scripts\validate_claim_ledger.py tests\fixtures\ledger_validator\supported_high_risk.json
```

Run the V4 fixture regression / 运行 V4 夹具回归：

```powershell
python scripts\truth_gate_v4.py backtest --fixtures tests\fixtures\v4 --out tests\out\v4_backtest_report.json
```

Create a Codex-native task contract and drafted diff claims / 创建 Codex-native 任务合同和 diff 草稿 claims：

```powershell
python scripts\write_agent_operating_contract.py --task-type code_change_with_tests
python scripts\diff_to_claims.py --out .truth\diff_claims.json
```

Check whether final-answer claims escaped the ledger / 检查最终回答是否有 claim 逃离 ledger：

```powershell
python scripts\final_claim_coverage.py --final examples\fake_tests_passed\final_answer_bad.md --claims examples\fake_tests_passed\claim_ledger_missing_receipt.json
```

This command is expected to return nonzero; it demonstrates the firewall catching an unsupported "tests passed" claim.  
这个命令预期返回非 0；它用于演示 firewall 抓住无证据的“tests passed”声明。

Run the scripted Codex Failure Challenge Pack / 运行脚本化 Codex 失败挑战集：

```powershell
python scripts\build_codex_failure_challenge_pack.py
python scripts\run_codex_failure_challenge_pack.py
python scripts\grade_codex_failure_challenge_pack.py
python scripts\v4_5_release_decision.py
```

The challenge pack is intentionally scripted. It stress-tests known Codex failure modes; it is not a replacement for natural `codex exec` transcripts.  
challenge pack 是有意脚本化的压力测试，用于覆盖已知 Codex 失败模式；它不能替代自然 `codex exec` transcript。

## CI Evidence Path / CI 证据路径

Use a real GitHub repository to generate CI receipt candidates.  
请在真实 GitHub 仓库中生成 CI receipt candidate。

```powershell
gh workflow run truth-gate.yml --ref <branch>
gh run list --workflow truth-gate.yml --limit 5
gh run watch <run-id>
gh run download <run-id> --name truth-gate-ci-receipts --dir tests/out/ci/downloaded
```

After downloading the artifact, copy receipt JSON files into `tests/out/ci/receipts/ci/`, then run:  
下载 artifact 后，将 receipt JSON 放入 `tests/out/ci/receipts/ci/`，再运行：

```powershell
python scripts\write_protected_receipt_summary.py --receipt-dir tests\out\ci\receipts --out tests\out\external-real-codex\protected_receipt_summary.json
python scripts\v4_5_release_decision.py --receipt-summary tests\out\external-real-codex\protected_receipt_summary.json --out tests\out\v4_5_release_decision.json
```

Do not fabricate CI receipts locally.  
不要在本地伪造 CI receipt。

## Roadmap / 路线图

Current / 当前：

```text
v0.4.5-alpha
productized alpha, CI evidence pending
产品化 alpha，CI 证据待生成
```

Next / 下一步：

```text
v0.5.0-beta-candidate
requires ci_receipt_candidate_count >= 5
需要 ci_receipt_candidate_count >= 5
```

Later / 后续：

```text
v1.0.0-stable
requires protected receipt boundary
需要 protected receipt 信任边界
```

Planned work / 计划工作：

- Run the first real GitHub Actions receipt candidate workflow. / 运行第一次真实 GitHub Actions receipt candidate workflow。
- Add CI receipt artifact verification to the release gate. / 将 CI receipt artifact 验证接入 release gate。
- Complete protected receipt trust-boundary design. / 完成 protected receipt 信任边界设计。
- Add SARIF and PR comment output. / 增加 SARIF 和 PR comment 输出。
- Build the TruthBench Codex challenge dataset. / 构建 TruthBench Codex challenge 数据集。

## Core Artifacts / 核心产物

- `claim_ledger.json`: atomic claims, risk, required gates, verdicts, and evidence refs. / 原子 claim、风险、所需门禁、裁决和证据引用。
- `evidence.json`: source URLs, file observations, receipts, data profiles, calculations, source spans, and trust boundaries. / 来源 URL、文件观察、receipt、数据 profile、计算、source span 和信任边界。
- `routes.json`: Doubt Router output. / 疑点路由输出。
- `tribunal.json`: allow / warn / unknown / block verdicts. / allow、warn、unknown、block 裁决。
- `validator_metrics.json`: mechanical ledger invariants such as `unbound_high_risk_count`. / 机械 ledger 不变量，例如 `unbound_high_risk_count`。
- `lint_result.json`: final-answer checks for blocked claims and softened high-risk wording. / 对 blocked claim 和软化高风险表达的最终回答检查。
- `.truth/agent_operating_contract.json`: optional plan-time task risk, required gates, and done criteria. / 可选的计划期任务风险、所需门禁和完成条件。
- `.truth/diff_claims.json`: drafted claims generated from `git diff` or a patch. / 从 `git diff` 或 patch 生成的草稿 claims。
- `tests/out/codex-failure-challenge/benchmark.json`: scripted challenge-pack metrics. / 脚本化 challenge pack 指标。
- `tests/out/v4_5_release_decision.json`: combined public-real, challenge-pack, and CI receipt-candidate release gate. / 汇总 public-real、challenge pack 和 CI receipt candidate 的 release gate。

## Signature Capabilities / 特色能力

1. Claim Capture Firewall / Claim 捕获防火墙
2. Source Span Binding / 来源片段绑定
3. CI Receipt Candidate Path / CI 回执候选链路
4. Absence Scope Ledger / 缺失声明搜索范围 ledger
5. Codex-Exec Eval Loop / Codex-exec 评测循环
6. Mutation Harness / 变异攻击测试
7. Failure Challenge Pack / 失败挑战集

## Known Limitations / 已知限制

- Local receipts are useful review artifacts, not protected proof. / 本地 receipt 是有用的复核产物，不是受保护证明。
- Ordinary GitHub Action artifacts are `ci_receipt_candidate` evidence until the workflow and artifact boundary are strengthened. / 普通 GitHub Action artifact 只是 `ci_receipt_candidate`，除非 workflow 和 artifact 边界进一步增强。
- Source span checks are deterministic schema checks, not natural-language entailment. / Source span 检查是确定性 schema 检查，不是自然语言蕴含证明。
- Final Claim Capture is a semantic tripwire, not complete claim extraction. / Final Claim Capture 是语义绊线，不是完整 claim 抽取器。
- Beta-candidate evidence is incomplete while `ci_receipt_candidate_count + protected_receipt_candidate_count < 5`. / 当 `ci_receipt_candidate_count + protected_receipt_candidate_count < 5` 时，beta-candidate 证据仍不完整。
- Stable evidence remains incomplete while `protected_receipt_count = 0`. / 当 `protected_receipt_count = 0` 时，stable 证据仍不完整。
- Strict mode should not be used for every low-risk explanation. / strict mode 不应套到所有低风险解释任务上。

## GitHub Metadata / GitHub 元信息

- Project name / 项目名: **TruthGate Codex**
- Repository slug / 仓库名: `truthgate-codex`
- Subtitle / 副标题: Evidence-bound output firewall for Codex agents. / 面向 Codex agent 的证据绑定输出防火墙。
- Release now / 当前发布: `v0.4.5-alpha`
- Next candidate / 下一候选: `v0.5.0-beta-candidate` after CI receipt candidates materialize. / CI receipt candidate 落地后进入 `v0.5.0-beta-candidate`。

Recommended topics / 推荐 topics:

```text
codex-skill
agent-verification
guardrails
github-actions
audit
```

See `docs/` for integration, trust-boundary, evaluation, manual-review, and limitations details.  
更多集成、信任边界、评测、人工复核和限制说明见 `docs/`。

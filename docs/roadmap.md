# Roadmap

# 路线图

TruthGate Codex v0.5.0-beta-candidate is a Codex-native skill and audit sidecar backed by CI receipt candidates. The next major step is not to add more gates. The next step is to define the runtime boundary.

TruthGate Codex v0.5.0-beta-candidate 当前是一个已有 CI receipt candidate 支撑的 Codex-native skill 和审计侧车。下一次主要跃迁不是继续增加 gate，而是定义 Runtime 边界。

> We are not adding more gates until the runtime boundary is defined.
>
> 在 Runtime 边界定义清楚之前，不再继续增加 Gate。

## Current: v0.5.0-beta-candidate

## 当前：v0.5.0-beta-candidate

```text
TruthGate Codex v0.5.0-beta-candidate
Public released
CI receipt candidate backed
ci_receipt_candidate_count = 9
protected_receipt_count = 0
Not stable
Protected receipt not yet established
```

```text
TruthGate Codex v0.5.0-beta-candidate
已公开发布
已有 CI receipt candidate 支撑
ci_receipt_candidate_count = 9
protected_receipt_count = 0
不是 stable
protected receipt 尚未建立
```

Current capabilities:

当前能力：

- Codex-native skill / audit sidecar.
- Claim ledger.
- Evidence matrix.
- Final-answer firewall.
- Source span binding.
- Absence scope ledger.
- Mutation harness.
- Codex-exec evaluation.
- CI receipt candidate path.

- Codex-native skill / 审计侧车。
- Claim ledger。
- Evidence matrix。
- Final-answer firewall。
- Source span binding。
- Absence scope ledger。
- Mutation harness。
- Codex-exec evaluation。
- CI receipt candidate path。

Current release discipline:

当前发布纪律：

- Do not claim stable.
- Do not claim hallucination elimination.
- Do not claim protected receipt support.
- Keep `not stable` until a stronger protected receipt boundary exists.

- 不声称 stable。
- 不声称消灭幻觉。
- 不声称 protected receipt 支持。
- 已有真实 GitHub Actions artifacts 产生 CI receipt candidates；在更强 protected receipt boundary 建立前，继续保持 `not stable`。

## v0.5: TruthGate CLI + Runtime Shell

## v0.5：TruthGate CLI + Runtime Shell

Goal: unify the current script collection behind a stable runtime entry point.

目标：把当前脚本集合收束到稳定的 runtime 入口后面。

Proposed commands:

建议命令：

```bash
truthgate verify
truthgate audit
truthgate release
truthgate doctor
```

Expected outputs:

预期产物：

- Unified CLI.
- Stable config loading.
- Consistent JSON output.
- Consistent exit codes.
- Runtime status report.

- 统一 CLI。
- 稳定配置加载。
- 一致 JSON 输出。
- 一致退出码。
- Runtime 状态报告。

Non-goals:

非目标：

- Do not add new gates.
- Do not weaken current validators.
- Do not hide evidence gaps.
- Do not claim protected receipt support until real trust boundaries exist.

- 不新增 gate。
- 不削弱现有 validator。
- 不隐藏证据缺口。
- 在真实信任边界存在之前，不声称 protected receipt 支持。

## v0.6: Policy Engine

## v0.6：Policy Engine

Goal: move hardcoded gate requirements into configurable YAML policies.

目标：把硬编码 gate requirements 迁移为可配置 YAML policies。

Example:

示例：

```yaml
policies:
  test_result:
    require:
      - receipt

  absence:
    require:
      - searched_scope
      - query_or_command
      - timestamp
      - negative_evidence

  citation:
    require:
      - source_span

  data_result:
    require:
      - replay
```

Expected outputs:

预期产物：

- `truthgate.yaml`.
- Policy loader.
- Policy validation.
- Policy-driven claim checks.
- Repo/team profile support.

- `truthgate.yaml`。
- Policy loader。
- Policy validation。
- Policy-driven claim checks。
- Repo/team profile support。

Non-goals:

非目标：

- Do not create a complex DSL yet.
- Do not make policy evaluation opaque.
- Do not make low-risk tasks overly strict.

- 暂不创建复杂 DSL。
- 不让 policy evaluation 变成黑盒。
- 不让低风险任务被过度 strict 化。

## v0.7: Evidence Graph

## v0.7：Evidence Graph

Goal: upgrade `claim -> evidence_refs` into a traceable evidence graph.

目标：把 `claim -> evidence_refs` 升级为可追踪的 evidence graph。

Target model:

目标模型：

```text
final answer sentence
  -> claim
    -> evidence
      -> receipt
        -> command
          -> artifact
            -> CI run
```

Expected outputs:

预期产物：

- Evidence graph JSON.
- Graph validator.
- Graph export.
- Claim-to-final-answer trace.
- Artifact hash linkage.

- Evidence graph JSON。
- Graph validator。
- Graph export。
- 从 claim 到 final answer 的 trace。
- Artifact hash linkage。

Why this matters:

为什么重要：

TruthGate should not only say whether a claim is allowed. It should show why, through which evidence path, and under which trust boundary.

TruthGate 不应该只说某条 claim 能不能放行。它还应该展示为什么放行、通过哪条证据路径放行、处在哪个信任边界下。

## v0.8: Verification DSL

## v0.8：Verification DSL

Goal: let teams express verification rules without editing Python.

目标：让团队不改 Python 也能表达验证规则。

Example direction:

示例方向：

```text
VERIFY claim "No risk found"
REQUIRE search_scope
REQUIRE negative_evidence
REQUIRE command
REQUIRE timestamp
```

This is deferred until the runtime and policy boundary are stable.

这一步延后到 runtime 和 policy 边界稳定之后。

## v1.0: Codex-Native Trust Runtime

## v1.0：Codex-Native Trust Runtime

Goal: make TruthGate the trust layer around Codex-style workflows.

目标：让 TruthGate 成为 Codex-style workflow 外围的可信执行层。

Target role:

目标职责：

```text
Codex builds.
TruthGate routes, verifies, blocks, allows, and releases.
```

```text
Codex 负责构建。
TruthGate 负责路由、验证、阻断、放行和发布。
```

## Deferred

## 延后事项

These are important, but they should wait until v0.5-v0.7 are stable:

这些方向重要，但应等 v0.5-v0.7 稳定后再推进：

- Full Verification DSL.
- Claim database.
- Agent memory.
- External observability integrations.
- Stable protected receipt model.

- 完整 Verification DSL。
- Claim database。
- Agent memory。
- 外部 observability 集成。
- 稳定 protected receipt model。

## Beta and Stable Evidence Gates

## Beta 和 Stable 证据门槛

Beta candidate requires:

Beta candidate 需要：

- Real CI receipt candidates.
- Public-real Codex evaluation evidence.
- No unbound high-risk claims.
- No uncovered high-risk final-answer claims.
- Documented trust boundaries.

- 真实 CI receipt candidates。
- Public-real Codex evaluation evidence。
- 没有 unbound high-risk claims。
- 没有 uncovered high-risk final-answer claims。
- 有记录的 trust boundaries。

Stable requires a stronger protected receipt boundary. CI receipt candidates alone are not stable evidence.

Stable 需要更强的 protected receipt boundary。仅有 CI receipt candidates 还不是 stable evidence。

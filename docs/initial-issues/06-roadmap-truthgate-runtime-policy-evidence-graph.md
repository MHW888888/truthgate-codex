# Roadmap: TruthGate Runtime, Policy Engine, and Evidence Graph

# Roadmap：TruthGate Runtime、Policy Engine 和 Evidence Graph

TruthGate Codex v0.4.5-alpha is currently a Codex-native skill / audit sidecar.

TruthGate Codex v0.4.5-alpha 当前是一个 Codex-native skill / 审计侧车。

The next major leap is not adding more gates. The next leap is turning TruthGate from a script collection into a verification runtime.

下一次主要跃迁不是增加更多 gate，而是把 TruthGate 从脚本集合升级为验证运行时。

> We are not adding more gates until the runtime boundary is defined.
>
> 在 Runtime 边界定义清楚之前，不再继续增加 Gate。

## Current state

## 当前状态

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

Current release state:

当前发布状态：

```text
v0.4.5-alpha
Productized alpha
CI-ready
CI evidence pending
Not beta
Not stable
```

```text
v0.4.5-alpha
产品化 alpha
CI-ready
CI 证据待生成
不是 beta
不是 stable
```

## v0.5 - TruthGate CLI + Runtime Shell

## v0.5 - TruthGate CLI + Runtime Shell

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

## v0.6 - Policy Engine

## v0.6 - Policy Engine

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

Non-goals:

非目标：

- Do not create a complex DSL yet.
- Do not make policy evaluation opaque.
- Do not make low-risk tasks overly strict.

- 暂不创建复杂 DSL。
- 不让 policy evaluation 变成黑盒。
- 不让低风险任务被过度 strict 化。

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

## v0.7 - Evidence Graph

## v0.7 - Evidence Graph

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

## v0.8 - Verification DSL

## v0.8 - Verification DSL

Goal: let teams express verification rules without editing Python.

目标：让团队不改 Python 也能表达验证规则。

This is deferred until the runtime and policy boundary are stable.

这一步延后到 runtime 和 policy 边界稳定之后。

## v1.0 - Codex-Native Trust Runtime

## v1.0 - Codex-Native Trust Runtime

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

These are important, but should wait until v0.5-v0.7 are stable:

这些方向重要，但应等 v0.5-v0.7 稳定后再推进：

- Verification DSL.
- Claim database.
- Agent memory.
- External observability platform integrations.
- Stable protected receipt model.

- Verification DSL。
- Claim database。
- Agent memory。
- 外部 observability platform integrations。
- 稳定 protected receipt model。

## Release discipline

## 发布纪律

Do not promote beyond alpha unless evidence boundaries support it.

除非证据边界支持，否则不要越过 alpha。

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

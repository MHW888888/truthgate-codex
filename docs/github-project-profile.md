# TruthGate Codex GitHub Project Profile

# TruthGate Codex GitHub 项目资料

## Name / 名称

Public project name: **TruthGate Codex**  
公开项目名：**TruthGate Codex**

Repository slug: `truthgate-codex`  
仓库 slug：`truthgate-codex`

## Subtitle / 副标题

Evidence-bound output firewall for Codex agents.  
面向 Codex agent 的证据绑定输出防火墙。

## One-Line Positioning / 一句话定位

TruthGate Codex prevents unsupported high-risk claims from entering Codex final answers.  
TruthGate Codex 阻止无证据支持的高风险结论进入 Codex 最终回答。

## Disclaimer / 声明

TruthGate Codex is an unofficial Codex-native evidence-bound output firewall. It is not affiliated with OpenAI.  
TruthGate Codex 是非官方的 Codex-native 证据绑定输出防火墙，与 OpenAI 无隶属关系。

## Project Personality / 项目个性

Use these words / 推荐关键词：

```text
Codex-native
evidence-bound
receipt-aware
diff-aware
final-answer firewall
CI-ready
release-gated
```

```text
Codex-native
证据绑定
receipt-aware
diff-aware
最终回答防火墙
CI-ready
release-gated
```

Avoid these claims / 避免这些说法：

```text
eliminates hallucinations
guarantees truth
unforgeable
production stable
```

```text
消灭幻觉
保证真相
不可伪造
生产稳定
```

Preferred sentence / 推荐表述：

TruthGate Codex turns Codex hallucination risk into auditable engineering artifacts.  
TruthGate Codex 把 Codex 的幻觉风险转成可审计、可阻断、可复盘的工程产物。

## GitHub Topics / GitHub Topics

Full topic set / 完整 topics：

```text
codex
codex-skill
ai-agent
agent-verification
hallucination-detection
guardrails
evidence
ci
github-actions
audit
software-engineering
```

Recommended compact set / 推荐精简 topics：

```text
codex-skill
agent-verification
guardrails
github-actions
audit
```

## Release Naming / 发布命名

Current release / 当前发布：

```text
v0.5.0-beta-candidate
CI receipt candidate backed, not stable, protected receipt not yet established
已有 CI receipt candidate 支撑，不是 stable，protected receipt 尚未建立
```

Current beta candidate / 当前 beta candidate：

```text
v0.5.0-beta-candidate
CI receipt candidate backed
由 CI receipt candidate 支撑
```

Future stable release / 未来 stable：

```text
v1.0.0-stable
requires protected receipt boundary
需要 protected receipt 信任边界
```

## Initial GitHub Issues / 初始 GitHub Issues

1. Run first real GitHub Actions receipt candidate workflow  
   运行第一次真实 GitHub Actions receipt candidate workflow

2. Add CI receipt artifact verification to release gate  
   将 CI receipt artifact 验证接入 release gate

3. Complete protected receipt trust-boundary design  
   完成 protected receipt 信任边界设计

4. Add SARIF / PR comment output  
   增加 SARIF / PR comment 输出

5. Build TruthBench Codex challenge dataset  
   构建 TruthBench Codex challenge 数据集

## Current Blocker / 当前 Blocker

```text
ci_receipt_candidate_count = 9
blocker = protected_receipt_5_for_stable
decision = promote_to_v4_5_beta_candidate
```

The next meaningful step is a stronger protected receipt boundary for stable, not another local receipt simulation.
下一步有意义的推进是为 stable 建立更强 protected receipt 边界，而不是继续本地模拟 receipt。

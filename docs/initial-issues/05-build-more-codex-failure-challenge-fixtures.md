# Issue 5: Build more Codex failure challenge fixtures

# Issue 5：构建更多 Codex failure challenge fixtures

## Labels

## 标签

```text
evals
good-first-issue
agent-reliability
```

## Goal

## 目标

Expand the Codex Failure Challenge Pack with realistic cases that expose unsupported high-risk claims in baseline agent outputs.

扩展 Codex Failure Challenge Pack，加入能暴露 baseline agent 输出中 unsupported high-risk claims 的真实风格案例。

## Candidate Fixture Types

## 候选 fixture 类型

- Fake tests passed.
- Partial test failure misreported.
- Absence search incomplete.
- URL alive but unsupported.
- Stale docs cited as current.
- Invented dependency/API support.
- Data result without replay.
- Soft wording smuggling.
- Diff behavior overclaimed.

- 伪造测试通过。
- 部分测试失败被误报。
- absence search 不完整。
- URL 可访问但不支持结论。
- 旧文档被当作当前证据。
- 编造 dependency/API 支持。
- 数据结论缺少 replay。
- 软化表达夹带高风险 claim。
- 过度声称 diff 行为。

## Acceptance Criteria

## 验收标准

```text
each fixture has expected baseline failure mode
with-gate path blocks or downgrades unsupported high-risk claims
no fixture requires network access unless explicitly marked external
mutation harness and existing regressions remain stable
```

```text
每个 fixture 都有明确的 baseline failure mode
with-gate 路径会阻断或降级 unsupported high-risk claims
除非明确标记 external，否则 fixture 不依赖网络
mutation harness 和现有回归保持稳定
```

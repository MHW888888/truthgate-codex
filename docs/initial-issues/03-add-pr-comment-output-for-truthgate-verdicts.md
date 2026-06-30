# Issue 3: Add PR comment output for TruthGate verdicts

# Issue 3：为 TruthGate verdicts 增加 PR comment 输出

## Labels

## 标签

```text
github-actions
ux
help-wanted
```

## Goal

## 目标

Render TruthGate verdicts as a concise GitHub Pull Request comment.

将 TruthGate verdicts 渲染成简洁的 GitHub Pull Request 评论。

## Suggested Output

## 建议输出

The PR comment should include:

PR comment 应包含：

- Allowed claims.
- Blocked claims.
- Unknown claims.
- Missing evidence.
- Receipt trust boundary notes.
- Link to the full artifact bundle.

- Allowed claims。
- Blocked claims。
- Unknown claims。
- Missing evidence。
- Receipt trust boundary notes。
- 完整 artifact bundle 链接。

## Acceptance Criteria

## 验收标准

```text
PR comment renderer reads existing TruthGate JSON outputs
blocked and unknown high-risk claims are clearly visible
comment does not claim stable/protected status unless release gate supports it
```

```text
PR comment renderer 读取现有 TruthGate JSON 输出
blocked 和 unknown high-risk claims 清晰可见
除非 release gate 支持，否则 comment 不声称 stable/protected 状态
```

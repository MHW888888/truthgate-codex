# Issue 4: Add SARIF / JUnit output

# Issue 4：增加 SARIF / JUnit 输出

## Labels

## 标签

```text
ci
integration
help-wanted
```

## Goal

## 目标

Export TruthGate findings into CI-friendly formats for GitHub code scanning and test reporting.

将 TruthGate findings 导出为 CI 友好的格式，用于 GitHub code scanning 和测试报告。

## Proposed Formats

## 建议格式

- SARIF for blocked or uncovered high-risk claims.
- JUnit XML for regression and fixture results.
- Markdown summary for GitHub Step Summary.

- SARIF：用于 blocked 或 uncovered high-risk claims。
- JUnit XML：用于 regression 和 fixture results。
- Markdown summary：用于 GitHub Step Summary。

## Acceptance Criteria

## 验收标准

```text
SARIF output validates with GitHub code scanning expectations
JUnit output can be consumed by common CI test report tools
TruthGate verdict semantics remain unchanged
```

```text
SARIF 输出符合 GitHub code scanning 预期
JUnit 输出可被常见 CI test report 工具读取
TruthGate verdict 语义不变
```

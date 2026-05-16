# 06 Agent Harness 设计

本项目采用 Harness 式开发约束：让 AI Coding Agent 在明确规则、任务、质量门和反馈循环中工作。

## Harness 文件

```text
harness/
  context.md
  invariants.yaml
  task-board.yaml
  task-template.md
  quality-gates.md
```

## Agent 开发循环

```text
读取上下文 -> 领取任务 -> 检查不可变约束 -> 制定计划 -> 最小修改 -> 运行检查 -> 更新任务状态 -> 输出结果
```

## 质量门

每次修改至少满足：Python 可编译、测试通过或说明未通过原因、不破坏技术栈、不越过 browser-bridge 边界、不新增无必要框架、文档与代码一致。

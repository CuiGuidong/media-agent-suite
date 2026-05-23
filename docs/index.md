# 文档导航

本项目文档分为两层：

- `docs/` — 当前项目事实和长期知识
- `.agents/` — Agent 执行上下文和过程产物

## docs/ 文件地图

| 文件 | 权威来源 | 内容 |
|------|---------|------|
| [architecture.md](architecture.md) | 架构、模块职责、状态机、外部依赖 | 系统怎么组织 |
| [development.md](development.md) | 技术栈、本地环境、开发循环 | 怎么开发 |
| [operations.md](operations.md) | 启停、端口、日志、迁移、故障排查 | 怎么运行 |
| [interfaces.md](interfaces.md) | API 端点、browser-bridge 调用方式 | 怎么连接 |
| [domain-model.md](domain-model.md) | 16 张表、实体关系、业务规则 | 数据怎么组织 |
| [capabilities.md](capabilities.md) | 已实现/未实现功能、路线图 | 能做什么 |
| [risks.md](risks.md) | 发布安全、账号安全、数据采集边界 | 什么不能做 |
| [contracts/browser-bridge.md](contracts/browser-bridge.md) | BrowserBridgeClient 方法签名和错误约定 | 外部接口合同 |
| [contracts/browser-bridge-adaptation.md](contracts/browser-bridge-adaptation.md) | 跨项目协作需求 | browser-bridge 适配状态 |
| [adr/](adr/) | 已接受或已废弃的架构决策 | 为什么这样设计 |

## .agents/ 文件地图

| 文件 | 用途 |
|------|------|
| [.agents/context.md](../.agents/context.md) | Agent 接手上下文 |
| [.agents/invariants.yaml](../.agents/invariants.yaml) | 不可违反约束 |
| [.agents/quality-gates.md](../.agents/quality-gates.md) | 质量门 |
| [.agents/task-board.yaml](../.agents/task-board.yaml) | 任务看板 |
| [.agents/index.md](../.agents/index.md) | .agents 目录指南 |

## 读取顺序建议

1. 新接手：`AGENTS.md` → `.agents/context.md` → `.agents/task-board.yaml`
2. 开始开发：`.agents/task-board.yaml` → `docs/interfaces.md` 或 `docs/domain-model.md` → `.agents/invariants.yaml`
3. 运维问题：`docs/operations.md`
4. browser-bridge 集成：`docs/contracts/browser-bridge.md` → `docs/contracts/browser-bridge-adaptation.md`

# Agent 上下文

本项目是 AI 自媒体运营工作台（media-agent-suite）。不是浏览器自动化工具。

## 快速定位

| 问题 | 去哪里 |
|------|--------|
| 项目是什么、能做什么 | `docs/capabilities.md` |
| 系统架构和状态机 | `docs/architecture.md` |
| 领域模型（16 张表） | `docs/domain-model.md` |
| API 端点 | `docs/interfaces.md` |
| 本地开发环境 | `docs/development.md` |
| 启停和运维 | `docs/operations.md` |
| 风险和合规边界 | `docs/risks.md` |
| browser-bridge 合同 | `docs/contracts/browser-bridge.md` |
| 不可违反约束 | `.agents/invariants.yaml` |
| 质量门 | `.agents/quality-gates.md` |
| 当前任务 | `.agents/task-board.yaml` |

## 当前状态

- T001-T015 全部完成（基础功能 + 热点发现 + 对标博主商用升级 + AI 数据复盘）
- 待实现：T013 AI 选题生成、T014 AI 文案生成/改写、T016-T019 前端子视图、T020 账号管理 CRUD
- 已实现 Agent：`ReviewAgent`（可作为后续 Agent 参考模式）；`TopicAgent`、`CopywritingAgent` 仅骨架
- 前端已实现：首页总览、热点发现、对标博主监控看板
- 前端未实现：选题池、文案工作台、发布队列、数据复盘独立页面

## 外部依赖

browser-bridge 是外部浏览器基础设施，本地路径 `/home/cuiguidong/workspace/personal/projects/Python/browser-bridge-project`，本项目**只通过** `packages/integrations/browser_bridge/` 调用。

## 开发循环

读取上下文 → 领取任务 → 检查不可变约束 → 制定计划 → 最小修改 → 运行检查 → 更新任务状态 → 输出结果

# 系统架构

## 1. 总体架构

```text
Dashboard (React + Vite + TS)
  -> API Server (FastAPI + Uvicorn, 端口 18080)
    -> Core Domain Services (packages/core/)
      -> Storage (SQLAlchemy 2.x + Alembic)
      -> Agents (OpenAI-compatible LLM)
      -> BrowserBridgeClient (httpx)
        -> external browser-bridge (端口 17777)
          -> real browser + extension
  -> Worker (APScheduler)
    -> 定时采集指标、对标博主、热点
```

## 2. 组件说明

| 组件 | 职责 | 入口 |
|------|------|------|
| Dashboard | 运营工作台前端 | `apps/dashboard/src/` |
| API Server | 业务 API | `apps/api/main.py` |
| Worker | 后台定时任务 | `apps/worker/` |
| Core | 领域业务逻辑 | `packages/core/{topics,content,publishing,metrics,creators,trending}/` |
| Storage | ORM 模型和 Repository | `packages/storage/` |
| Agents | AI 内容能力（骨架） | `packages/agents/` |
| Integrations | 外部系统集成 | `packages/integrations/browser_bridge/` |

## 3. browser-bridge 边界

本项目**只能**通过 `BrowserBridgeClient`（`packages/integrations/browser_bridge/client.py`）调用外部 browser-bridge。

禁止绕过 client 直接发 HTTP 请求、直接写 DOM 选择器、直接调用 Playwright/Selenium/CDP。

详见 `contracts/browser-bridge.md`。

## 4. 状态机

### Topic

```text
idea -> evaluating -> approved -> drafting -> ready_to_publish -> published -> archived
```

### ContentVariant

```text
draft -> reviewing -> approved -> queued -> published -> abandoned
```

### PublishTask

```text
created -> preparing -> waiting_human_confirm -> published -> failed -> cancelled
```

### MetricSnapshot

指标快照不可修改，只能新增。所有指标必须保存时间序列快照。

## 5. 目录所有权

| 目录 | 所有者 | 职责边界 |
|------|--------|---------|
| `apps/api/` | API 层 | HTTP 路由、依赖注入、错误处理 |
| `apps/worker/` | Worker 层 | APScheduler job 注册和调度 |
| `apps/dashboard/` | 前端层 | React 页面、组件、API 客户端 |
| `packages/core/` | 领域层 | 业务逻辑、状态机、服务编排 |
| `packages/storage/` | 持久层 | ORM 模型、Repository、Alembic 迁移 |
| `packages/agents/` | AI 层 | LLM Agent（当前仅骨架） |
| `packages/integrations/` | 集成层 | 外部系统 HTTP 客户端 |

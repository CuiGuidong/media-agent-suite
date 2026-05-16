# 01 架构设计

## 1. 总体架构

```text
Dashboard
  -> API Server
    -> Core Domain Services
      -> Storage
      -> Agents
      -> BrowserBridgeClient
        -> external browser-bridge
          -> real browser + extension
```

## 2. 组件说明

- Dashboard：现代化 AI 内容工作台。
- API Server：FastAPI 服务，对外提供业务 API。
- Worker：APScheduler 任务进程。
- Core：领域业务层。
- Storage：SQLAlchemy、Repository、Alembic。
- Agents：AI 选题、文案、复盘。
- Integrations：外部系统集成层。

## 3. browser-bridge 调用原则

本项目只能通过 `BrowserBridgeClient` 调用外部 `browser-bridge`。

禁止绕过 client 直接发 HTTP 请求，禁止直接写 DOM 选择器，禁止直接调用 Playwright / Selenium / CDP。

## 4. 状态机

Topic：`idea -> evaluating -> approved -> drafting -> ready_to_publish -> published -> archived`

ContentVariant：`draft -> reviewing -> approved -> queued -> published -> abandoned`

PublishTask：`created -> preparing -> waiting_human_confirm -> published -> failed -> cancelled`

MetricSnapshot：指标快照不可修改，只能新增。

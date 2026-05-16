# 给 Codex / AI Coding Agent 的开场白

下面这段可以直接复制给 Codex。

---

你现在接手一个新项目：`media-agent-suite`。

这是一个 AI 自媒体运营工作台，目标是围绕选题、文案、多平台发布准备、作品监控、粉丝增长监控、对标博主追踪和数据复盘形成完整闭环。

请先不要写代码，先按顺序阅读以下文件并理解项目边界：

1. `AGENTS.md`
2. `README.md`
3. `docs/00-project-design.md`
4. `docs/02-technical-stack.md`
5. `docs/03-external-browser-bridge.md`
6. `harness/invariants.yaml`
7. `harness/task-board.yaml`

重要边界：

- 当前项目是独立业务系统。
- 浏览器执行能力来自外部 `browser-bridge` 项目。
- `browser-bridge` 本地路径是：`/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project`
- 如需理解 browser-bridge，请去该路径阅读它的 README、docs 和代码。
- 本项目不得直接操作浏览器，不得直接写 DOM 选择器，不得复制 browser-bridge 代码。
- 本项目只通过 HTTP API 调用 browser-bridge。

固定技术栈：

- 后端：Python 3.11+、FastAPI、SQLAlchemy 2.x、Alembic、Pydantic Settings、PyMySQL
- 数据库：局域网 MySQL 8.x
- Worker：第一阶段使用 APScheduler
- 前端：React + Vite + TypeScript + Tailwind CSS + shadcn/ui 风格 + Recharts
- AI：OpenAI-compatible 接口，后续可扩展 Dify、LM Studio

请先完成以下任务，不要跳跃开发：

1. 检查项目骨架完整度。
2. 阅读 `harness/task-board.yaml`。
3. 从 T001 开始，制定最小修改计划。
4. 实现 `BrowserBridgeClient` 的基础调用合同。
5. 补充必要测试。
6. 不要改动技术栈，不要新增框架，不要把 browser-bridge 内容复制进本项目。

你的每一步输出请包含：

- 本次目标
- 修改文件
- 验证方式
- 是否符合 `harness/invariants.yaml`

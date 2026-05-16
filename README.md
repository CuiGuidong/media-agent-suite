# media-agent-suite

AI 自媒体运营工作台：围绕选题、文案、多平台发布准备、作品监控、粉丝增长监控、对标博主追踪和数据复盘形成闭环。

本项目是独立业务系统，不直接操作浏览器，不直接编写站点 DOM 规则，而是通过外部 `browser-bridge` 服务完成真实浏览器页面读取与操作。

## 外部依赖

- browser-bridge 本地路径：`/home/cuiguidong/.openclaw/workspace/projects/browser-bridge-project`
- browser-bridge GitHub：`https://github.com/CuiGuidong/browser-bridge`
- 本项目建议路径：`/home/cuiguidong/.openclaw/workspace/projects/media-agent-suite`

推荐目录结构：

```text
/home/cuiguidong/.openclaw/workspace/projects/
  browser-bridge-project/
  media-agent-suite/
```

## 固定技术栈

后端：

- Python 3.11+
- FastAPI
- SQLAlchemy 2.x
- Alembic
- Pydantic Settings
- PyMySQL
- MySQL 8.x，使用局域网 MySQL
- APScheduler 作为第一阶段任务调度器

前端：

- React
- Vite
- TypeScript
- Tailwind CSS
- shadcn/ui 风格
- Recharts

AI：

- OpenAI-compatible LLM 接口
- 可扩展接入 Dify、LM Studio、本地模型

浏览器执行：

- 外部 `browser-bridge` HTTP API

## 核心边界

`media-agent-suite` 负责：

- 账号与平台管理
- 选题库
- 文案生产流水线
- 多平台版本管理
- 发布任务与人工确认流程
- 作品指标监控
- 对标博主追踪
- 数据看板和复盘分析

`browser-bridge` 负责：

- 打开真实浏览器页面
- 使用真实登录态读取页面
- 通过浏览器扩展执行站点语义动作
- 准备发布、读取作品、读取账号指标、读取评论等页面能力

## 开发入口

AI Agent / Codex 接手时请按顺序阅读：

1. `AGENTS.md`
2. `docs/00-project-design.md`
3. `docs/02-technical-stack.md`
4. `docs/03-external-browser-bridge.md`
5. `harness/invariants.yaml`
6. `harness/task-board.yaml`

## 本地配置

```bash
cp .env.example .env
```

然后修改：

```env
DATABASE_URL=mysql+pymysql://user:password@192.168.x.x:3306/media_agent_suite?charset=utf8mb4
BROWSER_BRIDGE_BASE_URL=http://127.0.0.1:18789
```

## MVP 开发顺序

1. 建立数据库模型与 Alembic 迁移
2. 实现 BrowserBridgeClient 基础合同
3. 实现选题库 API
4. 实现文案版本 API
5. 实现小红书准备发布任务
6. 实现作品指标快照采集
7. 实现前端工作台首页
8. 实现对标博主追踪

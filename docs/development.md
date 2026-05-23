# 开发指南

## 技术栈

### 后端

- Python 3.11+（推荐 3.13）
- FastAPI + Uvicorn
- SQLAlchemy 2.x
- Alembic
- Pydantic Settings
- PyMySQL + httpx

### 数据库

- MySQL 8.x（局域网实例，utf8mb4 字符集）
- 不使用 SQLite 作为业务数据库
- 不使用 PostgreSQL

### Worker

第一阶段：APScheduler。后期需要多 worker 并发、重试和任务队列时，再升级 Celery + Redis。

### 前端

- React + Vite + TypeScript
- Tailwind CSS + shadcn/ui 风格
- Recharts
- 不采用传统后台风格，不默认使用 Ant Design

### AI

默认：OpenAI-compatible API（模型通过 `LLM_MODEL` 配置）。可扩展：Dify、LM Studio、本地模型。

### 浏览器执行

外部：browser-bridge（端口 17777）。

## 本地环境

### 环境要求

| 组件 | 最低版本 | 说明 |
|------|---------|------|
| Python | 3.11+ | 推荐 3.13 |
| Node.js | 18+ | Dashboard 构建和开发 |
| MySQL | 8.x | 局域网实例，utf8mb4 |
| npm | 9+ | 随 Node.js 安装 |
| browser-bridge | 运行中 | 端口默认 17777 |

### 安装

```bash
# Python 虚拟环境
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

# 环境变量
cp .env.example .env
# 编辑 .env 配置 DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, BROWSER_BRIDGE_BASE_URL, LLM_*

# 数据库初始化
mysql -h 192.168.31.232 -u root -p -e "CREATE DATABASE IF NOT EXISTS media_agent_suite CHARACTER SET utf8mb4;"
.venv/bin/python -m alembic upgrade head

# 前端依赖
cd apps/dashboard && npm install && cd ../..
```

### 验证安装

```bash
make compile   # Python 编译检查
make lint      # 代码规范检查
make test      # 单元测试（需要 MySQL）
```

## 开发循环

1. 从 `.agents/task-board.yaml` 领取任务
2. 阅读相关 docs
3. 检查 `.agents/invariants.yaml` 约束
4. 编写代码（最小修改原则）
5. 运行检查：`make compile && make lint && make test`
6. 更新任务状态
7. 提交变更

### 新增 API 端点

1. `packages/core/entities.py` — 定义 Pydantic schema
2. `packages/storage/models.py` — 定义 SQLAlchemy model（如需要）
3. `packages/storage/repositories.py` — 添加 repository 方法
4. `packages/core/<domain>/service.py` — 添加 service 方法
5. `apps/api/routes/<domain>.py` — 添加路由
6. `apps/api/main.py` — 注册路由（如新文件）
7. 添加测试

### 新增数据库迁移

```bash
.venv/bin/python -m alembic revision --autogenerate -m "描述变更"
.venv/bin/python -m alembic upgrade head
```

### 前端开发

```bash
cd apps/dashboard
npm run dev    # 开发服务器，支持热重载
npm run build  # 生产构建
```

API 调用集中在 `apps/dashboard/src/lib/api.ts`。

## Makefile 命令

```bash
make compile   # python -m compileall apps packages tests
make lint      # ruff check
make test      # pytest
make run-api   # 前台运行 API（带热重载）
make run-worker # 前台运行 Worker
```

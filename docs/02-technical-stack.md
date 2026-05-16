# 02 技术栈

## 已固定技术栈

### 后端

- Python 3.11+
- FastAPI
- SQLAlchemy 2.x
- Alembic
- Pydantic Settings
- PyMySQL
- httpx

### 数据库

- MySQL 8.x
- 使用局域网 MySQL
- 默认字符集：utf8mb4
- 不使用 SQLite 作为业务数据库
- 不使用 PostgreSQL

### Worker

第一阶段：APScheduler。

后期任务量大、需要多 worker 并发、重试和任务队列时，再升级 Celery + Redis。

### 前端

- React
- Vite
- TypeScript
- Tailwind CSS
- shadcn/ui 风格
- Recharts

不采用传统后台风格，不默认使用 Ant Design。

### AI

默认：OpenAI-compatible API。

可扩展：Dify、LM Studio、本地模型、OpenRouter、通义千问兼容接口。

### 浏览器执行

外部：browser-bridge。

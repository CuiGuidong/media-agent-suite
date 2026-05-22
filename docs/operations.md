# 运维指南

## 快速启动

```bash
./scripts/start.sh          # 启动全部: API + Worker + Dashboard
./scripts/start.sh api      # 仅启动 API
./scripts/start.sh worker   # 仅启动 Worker
./scripts/start.sh dashboard # 仅启动 Dashboard
```

启动脚本自动执行：Python 虚拟环境检查、MySQL 连接检查、Alembic 迁移自动升级、端口就绪等待、PID 文件管理。

### 停止和状态

```bash
./scripts/start.sh stop     # 停止所有服务
./scripts/start.sh status   # 查看状态
./scripts/start.sh logs api       # 实时跟踪 API 日志
./scripts/start.sh logs worker    # 实时跟踪 Worker 日志
./scripts/start.sh logs dashboard # 实时跟踪 Dashboard 日志
```

日志文件位于 `logs/` 目录。

### 开发模式

```bash
make run-api      # 前台运行 API（带热重载）
make run-worker   # 前台运行 Worker
cd apps/dashboard && npm run dev  # Dashboard 开发服务器
```

## 服务架构

```text
┌─────────────────────────────────────────────────────┐
│                    用户浏览器                          │
│              http://localhost:5173                    │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│          Dashboard (Vite + React + TS)               │
│                    端口 5173                          │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP API
┌──────────────────────▼──────────────────────────────┐
│            API Server (FastAPI + Uvicorn)             │
│                    端口 18080                         │
└──────┬────────────────────────────────┬─────────────┘
       │                                │
┌──────▼──────┐                ┌────────▼─────────────┐
│  MySQL 8.x  │                │  BrowserBridgeClient  │
│  局域网实例   │                │       httpx           │
│  3306 端口   │                └────────┬─────────────┘
└─────────────┘                         │
                               ┌────────▼─────────────┐
                               │    browser-bridge     │
                               │      端口 17777       │
                               └──────────────────────┘

┌──────────────────────────────────────────────────────┐
│           Worker (APScheduler 后台进程)                │
│  - 每 30 分钟: 采集已发布作品指标快照                    │
│  - 每 120 分钟: 采集对标博主动态                        │
│  - 每 150 分钟: 采集热点发现                            │
└──────────────────────────────────────────────────────┘
```

## 端口规划

| 服务 | 默认端口 | 环境变量 |
|------|---------|---------|
| API Server | 18080 | `APP_PORT` |
| Dashboard | 5173 | `DASHBOARD_PORT` |
| browser-bridge | 17777 | `BROWSER_BRIDGE_BASE_URL` |
| MySQL | 3306 | `DB_PORT` |

## 数据库运维

### 迁移管理

```bash
.venv/bin/python -m alembic current              # 查看当前版本
.venv/bin/python -m alembic upgrade head          # 升级到最新
.venv/bin/python -m alembic revision --autogenerate -m "描述"  # 生成新迁移
.venv/bin/python -m alembic downgrade -1          # 回滚一步
```

### 种子数据

```bash
.venv/bin/python scripts/seed_real_dashboard_data.py  # 通过 browser-bridge 搜索真实数据
.venv/bin/python scripts/seed_creator_data.py         # 创建对标博主种子数据
```

## Worker 定时任务

| 任务 | 间隔 | 说明 |
|------|------|------|
| `collect_due_post_metrics` | 30 分钟 | 采集已发布作品指标快照 |
| `collect_creator_watch_targets` | 120 分钟 | 采集对标博主动态 |
| `collect_trending` | 150 分钟 | 采集热点 + AI 分类评分 |

调整间隔：编辑 `.env` 中的 `METRICS_COLLECTION_INTERVAL_MINUTES`、`CREATOR_WATCH_INTERVAL_MINUTES`、`TRENDING_COLLECTION_INTERVAL_MINUTES`，重启 Worker 生效。

## 故障排查

### API 无法启动

```bash
lsof -i:18080           # 检查端口占用
cat logs/api.log        # 查看日志
# 常见原因: MySQL 连接失败、端口被占用、依赖缺失
```

### MySQL 连接失败

```bash
.venv/bin/python -c "
import pymysql
c = pymysql.connect(host='DB_HOST', port=3306, user='DB_USER', password='DB_PASSWORD', database='DB_NAME')
print('OK:', c.get_server_info()); c.close()
"
# 常见原因: cryptography 包缺失、MySQL 未启动、密码特殊字符未转义
```

### browser-bridge 不可用

```bash
curl http://127.0.0.1:17777/health       # 直接检查
curl http://localhost:18080/health/browser-bridge  # 通过本项目代理检查
# browser-bridge 未运行时: CRUD 操作正常，准备发布/采集会失败
```

### Dashboard 白屏

```bash
./scripts/start.sh status
ls apps/dashboard/node_modules/.package-lock.json
cd apps/dashboard && npm install && cd ../..
cat logs/dashboard.log
```

### 迁移冲突

```bash
.venv/bin/python -m alembic current
.venv/bin/python -m alembic history
.venv/bin/python -m alembic stamp head   # 强制标记（谨慎使用）
```

## 常用命令速查

| 操作 | 命令 |
|------|------|
| 一键启动全部 | `./scripts/start.sh` |
| 停止全部 | `./scripts/start.sh stop` |
| 查看状态 | `./scripts/start.sh status` |
| 查看日志 | `./scripts/start.sh logs api` |
| 安装依赖 | `.venv/bin/pip install -e ".[dev]"` |
| 编译检查 | `make compile` |
| 代码规范 | `make lint` |
| 运行测试 | `make test` |
| 数据库迁移 | `.venv/bin/python -m alembic upgrade head` |
| 种子数据 | `.venv/bin/python scripts/seed_real_dashboard_data.py` |
| API 文档 | `http://localhost:18080/docs` |
| Dashboard | `http://localhost:5173` |

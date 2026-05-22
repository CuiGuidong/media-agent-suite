#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# media-agent-suite 启动脚本
# 用法:
#   ./scripts/start.sh              # 启动全部服务 (API + Worker + Dashboard)
#   ./scripts/start.sh api          # 仅启动 API
#   ./scripts/start.sh worker       # 仅启动 Worker
#   ./scripts/start.sh dashboard    # 仅启动 Dashboard
#   ./scripts/start.sh stop         # 停止所有服务
#   ./scripts/start.sh status       # 查看服务状态
#   ./scripts/start.sh logs [svc]   # 查看日志 (api|worker|dashboard)
# ============================================================

PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
PID_DIR="$PROJECT_ROOT/.pids"
VENV_PYTHON="$PROJECT_ROOT/.venv/bin/python"
VENV_UVICORN="$PROJECT_ROOT/.venv/bin/uvicorn"

# ---- helpers ----

log_info()  { printf "\033[32m[INFO]\033[0m  %s\n" "$*"; }
log_warn()  { printf "\033[33m[WARN]\033[0m  %s\n" "$*"; }
log_error() { printf "\033[31m[ERROR]\033[0m %s\n" "$*"; }

# ---- load .env ----

load_env() {
  local env_file="$PROJECT_ROOT/.env"
  if [[ ! -f "$env_file" ]]; then
    log_error ".env file not found at $env_file"
    log_info  "Copy .env.example to .env and configure it."
    exit 1
  fi
  while IFS= read -r line || [[ -n "$line" ]]; do
    # skip empty lines and comments
    [[ -z "$line" || "$line" =~ ^[[:space:]]*# ]] && continue
    # skip lines without =
    [[ "$line" != *"="* ]] && continue
    local key="${line%%=*}"
    local value="${line#*=}"
    key="$(echo "$key" | xargs)"
    export "$key=$value"
  done < "$env_file"
}

load_env

API_HOST="${APP_HOST:-0.0.0.0}"
API_PORT="${APP_PORT:-18080}"
DASHBOARD_PORT="${DASHBOARD_PORT:-5173}"

mkdir -p "$LOG_DIR" "$PID_DIR"

check_venv() {
  if [[ ! -x "$VENV_PYTHON" ]]; then
    log_error "Python venv not found at $VENV_PYTHON"
    log_info  "Run: python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'"
    exit 1
  fi
}

check_node() {
  if ! command -v node &>/dev/null; then
    log_error "Node.js not found in PATH"
    exit 1
  fi
}

check_mysql() {
  log_info "Checking MySQL connectivity..."
  if ! "$VENV_PYTHON" -c "
import pymysql, sys, os
try:
    c = pymysql.connect(
        host=os.environ['DB_HOST'],
        port=int(os.environ.get('DB_PORT', '3306')),
        user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'],
        database=os.environ['DB_NAME'],
    )
    c.close()
except Exception as e:
    print(f'MySQL connection failed: {e}', file=sys.stderr)
    sys.exit(1)
" 2>&1; then
    log_error "Cannot connect to MySQL. Check .env configuration."
    exit 1
  fi
  log_info "MySQL connection OK"
}

ensure_migration() {
  log_info "Checking Alembic migration status..."
  cd "$PROJECT_ROOT"
  "$VENV_PYTHON" -m alembic upgrade head 2>&1 | tail -1
  log_info "Database schema is up to date"
}

wait_for_port() {
  local port=$1
  local name=$2
  local max_wait=${3:-15}
  local waited=0
  while ! (echo >/dev/tcp/127.0.0.1/$port) 2>/dev/null; do
    sleep 1
    waited=$((waited + 1))
    if [[ $waited -ge $max_wait ]]; then
      log_error "$name failed to start on port $port within ${max_wait}s"
      return 1
    fi
  done
  log_info "$name is ready on port $port"
}

is_running() {
  local pidfile="$PID_DIR/$1.pid"
  if [[ -f "$pidfile" ]]; then
    local pid
    pid=$(cat "$pidfile")
    if kill -0 "$pid" 2>/dev/null; then
      return 0
    fi
    rm -f "$pidfile"
  fi
  return 1
}

# ---- service management ----

start_api() {
  if is_running api; then
    log_warn "API already running (pid $(cat "$PID_DIR/api.pid"))"
    return 0
  fi
  check_venv
  check_mysql
  ensure_migration
  log_info "Starting API server on ${API_HOST}:${API_PORT}..."
  cd "$PROJECT_ROOT"
  nohup "$VENV_UVICORN" apps.api.main:app \
    --host "$API_HOST" \
    --port "$API_PORT" \
    --log-level info \
    > "$LOG_DIR/api.log" 2>&1 &
  echo $! > "$PID_DIR/api.pid"
  wait_for_port "$API_PORT" "API" 20
}

start_worker() {
  if is_running worker; then
    log_warn "Worker already running (pid $(cat "$PID_DIR/worker.pid"))"
    return 0
  fi
  check_venv
  check_mysql
  log_info "Starting APScheduler Worker..."
  cd "$PROJECT_ROOT"
  nohup "$VENV_PYTHON" -m apps.worker.main \
    > "$LOG_DIR/worker.log" 2>&1 &
  echo $! > "$PID_DIR/worker.pid"
  sleep 2
  if is_running worker; then
    log_info "Worker started (pid $(cat "$PID_DIR/worker.pid"))"
  else
    log_error "Worker failed to start. Check $LOG_DIR/worker.log"
    return 1
  fi
}

start_dashboard() {
  if is_running dashboard; then
    log_warn "Dashboard already running (pid $(cat "$PID_DIR/dashboard.pid"))"
    return 0
  fi
  # Kill any leftover process on the dashboard port (Vite spawns child processes)
  local port_pid
  port_pid=$(lsof -ti:"$DASHBOARD_PORT" 2>/dev/null || true)
  if [[ -n "$port_pid" ]]; then
    log_warn "Killing leftover process on port $DASHBOARD_PORT (pid $port_pid)"
    kill -9 $port_pid 2>/dev/null || true
    sleep 1
  fi
  check_node
  local dash_dir="$PROJECT_ROOT/apps/dashboard"
  # Clean Vite cache to avoid stale module issues
  rm -rf "$dash_dir/node_modules/.vite"
  if [[ ! -d "$dash_dir/node_modules" ]]; then
    log_info "Installing dashboard dependencies..."
    (cd "$dash_dir" && npm install --silent)
  fi
  log_info "Starting Dashboard on port ${DASHBOARD_PORT}..."
  cd "$dash_dir"
  nohup npx vite --host 0.0.0.0 --port "$DASHBOARD_PORT" \
    > "$LOG_DIR/dashboard.log" 2>&1 &
  echo $! > "$PID_DIR/dashboard.pid"
  wait_for_port "$DASHBOARD_PORT" "Dashboard" 30
}

stop_service() {
  local name=$1
  local pidfile="$PID_DIR/$name.pid"
  if [[ -f "$pidfile" ]]; then
    local pid
    pid=$(cat "$pidfile")
    if kill -0 "$pid" 2>/dev/null; then
      log_info "Stopping $name (pid $pid)..."
      kill "$pid" 2>/dev/null || true
      # wait up to 5s for graceful shutdown
      local waited=0
      while kill -0 "$pid" 2>/dev/null && [[ $waited -lt 5 ]]; do
        sleep 1
        waited=$((waited + 1))
      done
      if kill -0 "$pid" 2>/dev/null; then
        log_warn "Force killing $name (pid $pid)"
        kill -9 "$pid" 2>/dev/null || true
      fi
    fi
    rm -f "$pidfile"
    log_info "$name stopped"
  else
    log_warn "$name is not running"
  fi
}

stop_all() {
  stop_service api
  stop_service worker
  stop_service dashboard
}

show_status() {
  echo ""
  printf "%-12s %-8s %-10s %s\n" "SERVICE" "STATUS" "PID" "PORT"
  printf "%-12s %-8s %-10s %s\n" "-------" "------" "---" "----"
  for svc in api worker dashboard; do
    local status="stopped"
    local pid="-"
    local port="-"
    if is_running "$svc"; then
      status="running"
      pid=$(cat "$PID_DIR/$svc.pid")
    fi
    case $svc in
      api)       port="$API_PORT" ;;
      dashboard) port="$DASHBOARD_PORT" ;;
      worker)    port="-" ;;
    esac
    printf "%-12s %-8s %-10s %s\n" "$svc" "$status" "$pid" "$port"
  done
  echo ""
}

show_logs() {
  local svc="${1:-api}"
  local logfile="$LOG_DIR/$svc.log"
  if [[ ! -f "$logfile" ]]; then
    log_error "No log file found: $logfile"
    exit 1
  fi
  tail -f "$logfile"
}

# ---- main ----

case "${1:-all}" in
  all)
    start_api
    start_worker
    start_dashboard
    echo ""
    show_status
    log_info "All services started. Dashboard: http://localhost:${DASHBOARD_PORT}"
    log_info "API docs: http://localhost:${API_PORT}/docs"
    log_info "Stop all: ./scripts/start.sh stop"
    ;;
  api)       start_api ;;
  worker)    start_worker ;;
  dashboard) start_dashboard ;;
  stop)      stop_all ;;
  status)    show_status ;;
  logs)      show_logs "${2:-api}" ;;
  *)
    echo "Usage: $0 {all|api|worker|dashboard|stop|status|logs [svc]}"
    exit 1
    ;;
esac

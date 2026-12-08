# ============================================================
# 宠物健康档案与疫苗提醒系统 — 生产镜像
# 多阶段构建：前端构建 → 后端运行
# 用法：
#   构建  docker build -t pet-health-system:latest .
#   运行  docker run -p 8000:8000 --env-file .env pet-health-system:latest
# ============================================================

# ---------- 阶段 1：前端构建 ----------
FROM node:20-alpine AS web

WORKDIR /web

# 先把 package.json 拷过去单独装依赖，利用 Docker 缓存
COPY pet-front/package*.json ./
RUN npm ci --no-audit --no-fund

COPY pet-front/ ./
RUN npm run build


# ---------- 阶段 2：后端运行 ----------
FROM python:3.11-slim AS runtime

LABEL maintainer="pet-health-system"
LABEL description="宠物健康档案与疫苗提醒系统 — FastAPI + Vue3"
LABEL version="1.0.0"

WORKDIR /app

# 系统依赖：仅 pymysql 纯 Python，不需要装 mysqlclient 编译链
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# 先拷 requirements.txt，利用缓存
COPY pet_health_system/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 拷后端源码
COPY pet_health_system/ ./

# 强制删掉可能被误拷进来的 .env（安全 + 避免覆盖 compose 注入的环境变量）
RUN rm -f /app/.env /app/.env.* 2>/dev/null || true

# 从前端构建阶段拷构建产物，后端直接托管
COPY --from=web /web/dist ./frontend_dist

EXPOSE 8000

# 健康检查：平台托管/负载均衡器探测用
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# 定时任务在同一进程里跑，不能多 worker
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

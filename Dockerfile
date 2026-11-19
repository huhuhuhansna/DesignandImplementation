# 前端构建
FROM node:20-alpine AS web

WORKDIR /web
COPY pet-front/package*.json ./
RUN npm ci

COPY pet-front/ ./
# .env.production 里 VITE_API_BASE 为空，走同源
RUN npm run build


# 后端运行
FROM python:3.11-slim

WORKDIR /app

# 镜像里没有 mysqlclient 的编译依赖，这里只用 pymysql，不用装
COPY pet_health_system/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY pet_health_system/ ./
COPY --from=web /web/dist ./frontend_dist

EXPOSE 8000

# 定时任务在进程里跑，必须单 worker
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

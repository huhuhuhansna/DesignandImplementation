# Docker 故障排除指南

## 🔍 快速诊断

```bash
# 查看所有服务状态
docker-compose ps

# 查看实时日志（替换 service 为 app/mysql/ollama）
docker-compose logs -f app

# 检查网络连通性
docker network ls
docker network inspect <network_name>
```

---

## ❌ 常见问题排查

### 1. 服务无法启动 / `ERROR: Service 'xxx' failed to start`

**症状**：运行 `docker-compose up` 后立即错误

**排查步骤**：
```bash
# 查看详细错误日志
docker-compose logs app
docker-compose logs mysql
docker-compose logs ollama

# 检查磁盘空间（Ollama 模型 ~5GB）
df -h

# 检查 Docker 资源限制
docker stats
```

**常见原因**：
- ❌ 磁盘空间不足
- ❌ Docker 守护进程未运行
- ❌ 端口已被占用（8000/3306/11434）
- ❌ 权限问题

**解决方案**：
```bash
# 释放磁盘空间
docker system prune -a

# 检查占用的端口
lsof -i :8000
lsof -i :3306
lsof -i :11434

# 杀死占用进程（如果不是 Docker）
kill -9 <PID>

# 重启 Docker
# macOS/Windows: Docker Desktop 的设置 > 重启
# Linux: sudo systemctl restart docker
```

---

### 2. `ollama-pull` 服务一直在 `Pending`

**症状**：`docker-compose ps` 显示 `ollama-pull` 停留在拉取模型阶段，长时间没有进展

**排查步骤**：
```bash
# 查看 ollama-pull 的日志
docker-compose logs ollama-pull

# 检查 ollama 服务是否真的健康
docker exec pet-ollama ollama list
```

**常见原因**：
- ❌ 网络问题，Ollama 官方仓库访问慢
- ❌ 模型文件损坏，拉取中断
- ❌ Ollama 容器未完全启动

**解决方案**：
```bash
# 清理重试
docker-compose down -v
docker-compose up  # 重新拉取

# 或手动拉取（如果担心网络）
docker exec pet-ollama ollama pull qwen:1.8b

# 换个更小的模型测试
# 编辑 docker-compose.yml，改为：
# entrypoint: ["ollama", "pull", "tinyllama"]
# 然后 docker-compose up --build
```

**预计耗时**：
- `qwen:1.8b` → 2-5 分钟（模型 ~5GB）
- 网络好 / 本地镜像缓存 → 1-2 分钟

---

### 3. 应用无法连接 Ollama / `Connection refused`

**症状**：前端或后端日志显示 `http://ollama:11434 连接被拒绝`

**排查步骤**：
```bash
# 检查 Ollama 容器状态
docker-compose ps ollama

# 进入 app 容器测试网络连通
docker exec pet-app curl -v http://ollama:11434/api/tags

# 检查容器网络
docker network inspect <network_id>
```

**常见原因**：
- ❌ Ollama 容器未启动或崩溃
- ❌ 容器网络隔离问题
- ❌ 防火墙规则

**解决方案**：
```bash
# 重启 Ollama
docker-compose restart ollama

# 检查健康状态
docker-compose ps

# 如仍不行，完整重建
docker-compose down
docker-compose up --build
```

---

### 4. 数据库连接错误 / `Access denied for user 'root'@'localhost'`

**症状**：应用启动失败，数据库认证错误

**排查步骤**：
```bash
# 检查 MySQL 是否真的运行
docker-compose ps mysql

# 测试数据库凭证
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1"

# 查看 MySQL 日志
docker-compose logs mysql
```

**常见原因**：
- ❌ 密码不匹配（docker-compose.yml vs .env）
- ❌ MySQL 未完全启动（检查 healthcheck）
- ❌ 旧容器仍在运行

**解决方案**：
```bash
# 验证密码一致性
grep DB_PASSWORD .env
grep MYSQL_ROOT_PASSWORD docker-compose.yml

# 强制重建
docker-compose down
docker-compose up --build

# 如需重置数据库
docker volume rm <project_name>_mysql_data
docker-compose up
```

---

### 5. 前端页面加载成功但 API 调用失败 / CORS 错误

**症状**：`http://localhost:8000` 打开了，但点击功能显示跨域错误

**排查步骤**：
```bash
# 测试 API 直接访问
curl http://localhost:8000/docs

# 检查后端日志中的 CORS 配置
docker-compose logs app | grep -i cors

# 查看浏览器开发者工具的 Network 标签
```

**常见原因**：
- ❌ 前端使用了不同的域名/端口
- ❌ `CORS_ORIGINS` 配置不包含前端地址
- ❌ API 响应头缺失

**解决方案**：

*场景 1：Docker 内访问（正常情况）*
```bash
# 无需配置，前端和后端同源
# CORS_ORIGINS 可以留空
```

*场景 2：本地开发前端*
```bash
# 前端单独运行：npm run dev（5173 端口）
# 编辑 docker-compose.yml 或 .env：
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
docker-compose restart app
```

---

### 6. 模型加载缓慢 / `HTTP 504 Gateway Timeout`

**症状**：AI 功能请求超时，或 Ollama 响应很慢

**排查步骤**：
```bash
# 查看 Ollama 内存/CPU 使用
docker stats pet-ollama

# 查看模型是否完全加载
docker exec pet-ollama ollama list

# 测试直接调用 Ollama API
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen:1.8b","prompt":"hello"}'
```

**常见原因**：
- ❌ 内存不足，模型无法全部加载到 GPU/CPU
- ❌ 模型文件损坏
- ❌ 系统资源不足

**解决方案**：

*增加内存分配*：
```yaml
# docker-compose.yml 中的 ollama 服务
deploy:
  resources:
    limits:
      memory: 8G  # 增加到 8GB 或更多
```

*使用更小的模型*：
```bash
# 编辑 docker-compose.yml，改为：
entrypoint: ["ollama", "pull", "tinyllama"]  # 只有 274MB

# 或使用量化版本
entrypoint: ["ollama", "pull", "qwen:1.8b-q4_0"]  # 更小的量化版本
```

*启用 GPU 加速（如有 NVIDIA GPU）*：
```yaml
# 见下方"GPU 支持"
```

---

### 7. 磁盘满了 / `no space left on device`

**症状**：模型拉取中断或容器写入失败

**排查步骤**：
```bash
# 检查磁盘使用
df -h

# 查看 Docker 占用
docker system df

# 查看最大的镜像/volume
docker images
docker volume ls -q | xargs -I {} sh -c 'echo "Volume: {}"; du -sh /var/lib/docker/volumes/{}/_data 2>/dev/null'
```

**解决方案**：
```bash
# 清理未使用的镜像、容器、网络
docker system prune -a --volumes

# 清理特定 volume（⚠️ 会删除数据）
docker volume rm <volume_name>

# 或者扩展磁盘空间
```

---

### 8. 容器经常 Restart / `restart policy: always`

**症状**：容器启动一会儿就自动重启

**排查步骤**：
```bash
# 查看重启次数
docker-compose ps

# 查看容器出错日志（最后的日志）
docker-compose logs app | tail -50

# 查看容器内进程
docker exec pet-app ps aux
```

**常见原因**：
- ❌ 应用进程崩溃（Python 异常）
- ❌ 依赖服务未就绪
- ❌ 内存溢出

**解决方案**：
```bash
# 修改 restart 策略为 no，防止自动重启
# docker-compose.yml 中改为 restart: "no"
# 然后手动查看完整的错误日志

# 增加应用内存限制
deploy:
  resources:
    limits:
      memory: 2G
```

---

## 🚀 性能优化

### 启用 GPU 加速（NVIDIA）

**前提**：安装 NVIDIA GPU 和 `nvidia-docker`

```bash
# 1. 验证 NVIDIA Docker 支持
docker run --rm --gpus all nvidia/cuda:11.8.0-runtime-ubuntu22.04 nvidia-smi

# 2. 编辑 docker-compose.yml
# 在 ollama 服务添加：
deploy:
  resources:
    reservations:
      devices:
        - driver: nvidia
          count: 1
          capabilities: [gpu]

# 3. 启动并测试
docker-compose up
docker exec pet-ollama nvidia-smi  # 应该显示 GPU 使用
```

### 内存优化

```yaml
# docker-compose.yml 资源限制
services:
  mysql:
    deploy:
      resources:
        limits:
          memory: 2G
  ollama:
    deploy:
      resources:
        limits:
          memory: 8G
  app:
    deploy:
      resources:
        limits:
          memory: 2G
```

---

## 📊 监控和日志

### 实时监控

```bash
# 查看所有容器的 CPU/内存使用
docker stats

# 持续监控特定容器
docker stats pet-app --no-stream
```

### 持久化日志

编辑 `docker-compose.yml`：

```yaml
services:
  app:
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "5"
```

### 导出日志

```bash
# 导出所有日志到文件
docker-compose logs > system.log

# 导出特定服务的日志
docker-compose logs app > app.log
```

---

## 🔧 高级故障排除

### 清除 Docker 缓存重新构建

```bash
docker-compose down
docker system prune -a --volumes
docker-compose up --build --no-cache
```

### 进入容器调试

```bash
# 打开容器 shell
docker exec -it pet-app bash
docker exec -it pet-mysql bash
docker exec -it pet-ollama bash

# 容器内运行命令
docker exec pet-app python -c "import sys; print(sys.path)"
```

### 查看容器网络

```bash
# 列出所有网络
docker network ls

# 查看特定网络的容器
docker network inspect <network_name>

# 测试容器间连通性
docker exec pet-app ping ollama
docker exec pet-app ping mysql
```

---

## 📞 获取帮助

如果以上步骤都不能解决：

1. **收集诊断信息**：
```bash
# 生成诊断报告
docker-compose ps
docker-compose logs > docker-logs.txt
docker system df
docker stats --no-stream

# 共享这些信息给团队
```

2. **检查官方文档**：
   - Docker Compose: https://docs.docker.com/compose/
   - Ollama: https://github.com/ollama/ollama
   - MySQL: https://hub.docker.com/_/mysql

3. **清核心依赖版本**（CLAUDE.md）


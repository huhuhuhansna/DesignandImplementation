# Docker 快速参考

常用命令速查表。

---

## 🚀 启动和停止

```bash
# 启动所有服务
docker-compose up -d

# 启动并重新构建（修改代码后）
docker-compose up -d --build

# 停止所有服务
docker-compose stop

# 停止并删除容器
docker-compose down

# 完全清理（删除数据卷）⚠️
docker-compose down -v
```

---

## 📊 监控和日志

```bash
# 查看服务状态
docker-compose ps

# 实时查看所有日志
docker-compose logs -f

# 查看特定服务日志（最后 50 行）
docker-compose logs app --tail=50

# 导出日志到文件
docker-compose logs > system.log 2>&1
```

---

## 🔧 容器操作

```bash
# 进入容器命令行
docker exec -it pet-app bash

# 在容器内运行命令
docker exec pet-app python -m pytest

# 重启特定容器
docker-compose restart app

# 查看容器详细信息
docker inspect pet-app

# 查看容器资源使用
docker stats pet-app
```

---

## 💾 数据库操作

```bash
# 备份数据库
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > backup.sql

# 恢复数据库
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < backup.sql

# 直接执行 SQL
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT * FROM user LIMIT 5"

# 进入 MySQL shell
docker exec -it pet-mysql mysql -uroot -p123456
```

---

## 🧠 Ollama 操作

```bash
# 查看已加载的模型
docker exec pet-ollama ollama list

# 在 Ollama 内拉取新模型
docker exec pet-ollama ollama pull mistral

# 测试 Ollama API
curl http://localhost:11434/api/tags

# 测试生成（会稍微慢一点）
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{"model":"qwen:1.8b","prompt":"hello world","stream":false}'
```

---

## 🌐 网络调试

```bash
# 查看容器网络
docker network ls
docker network inspect <network_name>

# 从 app 容器测试连接
docker exec pet-app curl http://ollama:11434/api/tags
docker exec pet-app curl http://mysql:3306

# 从 app 容器 ping 其他服务
docker exec pet-app ping ollama
docker exec pet-app ping mysql
```

---

## 📦 镜像操作

```bash
# 查看本地镜像
docker images

# 构建镜像
docker build -t pet-health-system:v1.0 .

# 标记镜像
docker tag pet-health-system:latest my-registry/pet-health:v1.0

# 推送到仓库
docker push my-registry/pet-health:v1.0

# 删除镜像
docker rmi pet-health-system:latest
```

---

## 💾 存储卷操作

```bash
# 查看所有卷
docker volume ls

# 查看卷的详细信息
docker volume inspect ollama_models

# 清理未使用的卷 ⚠️
docker volume prune

# 手动备份卷
docker run --rm -v ollama_models:/data -v /tmp:/backup \
  alpine tar -czf /backup/ollama_backup.tar.gz /data
```

---

## 🧹 清理和优化

```bash
# 查看 Docker 磁盘使用
docker system df

# 删除所有未使用的容器、镜像、网络
docker system prune

# 删除包括未使用卷的所有残余物 ⚠️
docker system prune -a --volumes

# 删除构建缓存
docker builder prune
```

---

## 🔍 故障排查

```bash
# 查看容器完整日志
docker-compose logs app

# 查看容器的入口点
docker inspect pet-app | grep -A 5 '"Entrypoint"'

# 查看环境变量
docker inspect pet-app | grep -A 20 '"Env"'

# 查看挂载的卷
docker inspect pet-app | grep -A 10 '"Mounts"'

# 检查容器健康状态
docker inspect --format='{{.State.Health.Status}}' pet-mysql
```

---

## 📝 开发工作流

### 修改后端代码
```bash
# 1. 修改 pet_health_system/ 中的代码
# 2. 重建并启动
docker-compose up -d --build app

# 3. 查看日志确认无误
docker-compose logs -f app
```

### 修改前端代码
```bash
# 方式 1: Docker 内重新构建（需要重启）
docker-compose up -d --build

# 方式 2: 本地开发（推荐）
cd pet-front
npm run dev  # 启动 5173 端口的开发服务器
# 后端保持 Docker 运行，通过 CORS 通信
```

### 修改数据库 schema
```bash
# 1. 生成迁移脚本（推荐使用 Alembic）
# 2. 进入容器应用迁移
docker exec pet-app alembic upgrade head

# 3. 或手动 SQL
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < migration.sql
```

---

## 🔐 安全操作

```bash
# 查看容器的安全选项
docker inspect pet-app | grep -i "security"

# 以 root 身份进入容器（⚠️ 仅调试用）
docker exec -u 0 -it pet-app bash

# 查看容器的网络隔离
docker network inspect bridge
docker network inspect <project>_default

# 检查暴露的端口
docker port pet-app
docker port pet-mysql
```

---

## 📈 性能调优

```bash
# 实时监控所有容器
docker stats

# 只监控特定容器
docker stats pet-app

# 查看容器的 CPU 和内存限制
docker inspect pet-app | grep -i "memory\|cpu"

# 修改容器资源限制（已启动的容器）
docker update --memory 2g pet-app
docker update --cpus 2 pet-app
```

---

## 🔄 常见工作流

### 一键启动和测试
```bash
docker-compose down -v  # 完全清理
docker-compose up -d    # 启动所有
sleep 30                # 等待初始化
docker-compose logs     # 查看日志
curl http://localhost:8000  # 测试
```

### 迁移到新机器
```bash
# 源机器
docker-compose logs > logs.txt
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > db.sql
tar -czf backup.tar.gz docker-compose.yml .env db.sql

# 目标机器
tar -xzf backup.tar.gz
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < db.sql
docker-compose up -d
```

### 更新 Ollama 模型
```bash
# 当前运行 qwen:1.8b，要切换到 qwen:7b
# 编辑 docker-compose.yml:
# entrypoint: ["ollama", "pull", "qwen:7b"]

docker-compose down -v
docker-compose up -d
# 等待新模型拉取完成（5-10 分钟）
docker-compose ps  # 确认 ollama-pull 已退出
```

---

## 📞 快速诊断

```bash
# 一键诊断
echo "=== Docker Status ===" && \
docker-compose ps && \
echo -e "\n=== API Test ===" && \
curl -s http://localhost:8000 > /dev/null && echo "✅ API OK" || echo "❌ API Failed" && \
echo -e "\n=== Ollama Test ===" && \
curl -s http://localhost:11434/api/tags > /dev/null && echo "✅ Ollama OK" || echo "❌ Ollama Failed" && \
echo -e "\n=== Database Test ===" && \
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1" > /dev/null 2>&1 && echo "✅ DB OK" || echo "❌ DB Failed"
```


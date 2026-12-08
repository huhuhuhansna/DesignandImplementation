# 项目部署指南 - 从零开始

从 GitHub 克隆项目到系统上线的完整步骤。

---

## 📋 前置条件检查

在部署前，确保你的环境满足以下要求：

### 1. 安装 Docker

- **macOS/Windows**：下载 [Docker Desktop](https://www.docker.com/products/docker-desktop)
- **Linux**：
  ```bash
  sudo apt-get update
  sudo apt-get install docker.io docker-compose
  sudo usermod -aG docker $USER  # 避免 sudo
  ```

### 2. 验证 Docker 安装

```bash
docker --version       # 应显示 Docker 版本
docker-compose --version  # 应显示 Compose 版本
docker ps              # 应显示容器列表（可能为空）
```

### 3. 检查系统资源

```bash
# macOS/Linux
df -h                  # 至少 10GB 可用空间
free -h                # 至少 4GB 可用内存

# Windows：右键 C 盘 → 属性 → 查看可用空间
```

---

## 🚀 第一步：获取代码

### 方式 1：从 GitHub 克隆（推荐）

```bash
# 克隆项目
git clone https://github.com/huhuhuhansna/DesignandImplementation.git

# 进入项目目录
cd DesignandImplementation
```

### 方式 2：如果 GitHub 连接有问题

```bash
# 从本地复制（如果已有项目文件）
cp -r /path/to/DesignandImplementation ./
cd DesignandImplementation
```

---

## 🎯 第二步：快速启动（3 种方式）

### 方式 A：一键启动脚本（最简单）⭐ 推荐

**macOS / Linux:**
```bash
chmod +x docker-start.sh
./docker-start.sh
```

**Windows:**
```bash
docker-start.bat
```

**等待输出**：
```
✅ 系统启动完成
🌐 访问地址：http://localhost:8000
```

### 方式 B：用 Docker Compose 直接启动

```bash
# 启动所有服务（-d 表示后台运行）
docker-compose up -d

# 查看启动进度
docker-compose logs -f
```

### 方式 C：生产环境启动

```bash
# 使用生产配置（需要修改 .env.prod）
docker-compose --env-file .env.prod -f docker-compose.prod.yml up -d
```

---

## ⏳ 第三步：等待初始化

首次启动需要：
1. **拉取镜像** (~2-3 分钟)
2. **初始化 MySQL** (~1 分钟)
3. **启动 Ollama** (~1 分钟)
4. **拉取 LLM 模型** (~5-10 分钟，取决于网络)
5. **启动应用** (~1 分钟)

**总耗时：10-15 分钟左右**

### 查看启动进度

```bash
# 查看所有服务状态
docker-compose ps

# 查看实时日志
docker-compose logs -f

# 或查看特定服务日志
docker-compose logs -f ollama-pull  # 查看模型拉取进度
docker-compose logs -f app          # 查看应用启动
```

**如果看到这些日志说明成功了：**
```
mysql        | ready for connections
ollama       | Listening on 127.0.0.1:11434
ollama-pull  | Pulling complete
app          | Application startup complete
```

---

## ✅ 第四步：验证系统就绪

### 1. 打开前端页面

在浏览器访问：`http://localhost:8000`

应该看到登录界面。

### 2. 测试 API 文档

访问：`http://localhost:8000/docs`

应该看到 Swagger API 文档。

### 3. 测试数据库

```bash
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT COUNT(*) FROM pet_health_system.user"
```

应该返回用户数量。

### 4. 测试 Ollama

```bash
curl http://localhost:11434/api/tags
```

应该返回 JSON，包含 `qwen:1.8b` 模型。

---

## 🔐 第五步：登录和测试

### 测试账户（来自 init.sql）

| 角色 | 用户名 | 密码 |
|------|--------|------|
| 宠物主人 | owner1 | 123456 |
| 兽医 | doctor1 | 123456 |
| 管理员 | admin | 123456 |

### 完整功能测试流程

```bash
# 1. 用 owner1 登录 → 查看宠物列表
# 2. 用 doctor1 登录 → 生成接诊码
# 3. 用 owner1 使用接诊码 → 预约医生
# 4. 测试 AI 助手 → 输入问题查看 Ollama 回复
# 5. 上传宠物照片 → 检查文件是否保存
```

---

## 🛑 第六步：后续管理

### 停止服务

```bash
# 停止但保留数据
docker-compose stop

# 停止并删除容器（数据卷保留）
docker-compose down

# 完全清理（删除所有数据） ⚠️
docker-compose down -v
```

### 查看日志

```bash
# 查看最近 50 行日志
docker-compose logs --tail=50

# 实时跟踪特定服务
docker-compose logs -f app

# 导出日志到文件
docker-compose logs > system.log
```

### 备份数据

```bash
# 备份数据库
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > backup.sql

# 备份上传的照片
tar -czf photos_backup.tar.gz pet_health_system/static/

# 恢复数据库
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < backup.sql
```

### 重启特定服务

```bash
# 重启应用（修改代码后）
docker-compose restart app

# 重启数据库
docker-compose restart mysql

# 重启 Ollama
docker-compose restart ollama
```

---

## 🔧 常见部署场景

### 场景 1：本地开发（边改代码边测试）

```bash
# 1. 启动 Docker 中的后端和数据库
docker-compose up -d mysql ollama app

# 2. 单独启动前端开发服务器（实时热更新）
cd pet-front
npm install
npm run dev  # 启动 5173 端口

# 3. 修改代码后自动刷新
# 前端：自动 hot reload
# 后端：手动重启容器
docker-compose restart app
```

### 场景 2：服务器部署（Linux）

```bash
# 1. SSH 登录服务器
ssh user@server.com

# 2. 克隆项目
git clone https://github.com/huhuhuhansna/DesignandImplementation.git
cd DesignandImplementation

# 3. 创建生产环境配置
cat > .env.prod << 'EOF'
DB_PASSWORD=your_strong_password_123456
JWT_SECRET=your_jwt_secret_key_here
OLLAMA_MODEL=qwen:7b
EOF

# 4. 启动（后台持续运行）
docker-compose --env-file .env.prod -f docker-compose.prod.yml up -d

# 5. 配置自动重启和监控（可选）
# 见 DOCKER_MIGRATION.md
```

### 场景 3：云平台部署（AWS/阿里云）

```bash
# 1. 构建并推送镜像到容器仓库
docker build -t pet-health-system:latest .
docker tag pet-health-system:latest myregistry/pet-health:latest
docker push myregistry/pet-health:latest

# 2. 在云平台创建容器服务
# 关联 RDS MySQL 实例
# 配置环境变量
# 设置负载均衡和 HTTPS

# 详见 DOCKER_MIGRATION.md → "Docker 本地 → 云平台"
```

### 场景 4：更换 LLM 模型

```bash
# 当前用 qwen:1.8b，想用 mistral
# 编辑 docker-compose.yml:

# 改这行：
# entrypoint: ["ollama", "pull", "mistral"]

# 然后清理重新拉取
docker-compose down -v
docker-compose up

# 等待新模型拉取完成（5-10 分钟）
```

---

## ❌ 故障排查速查表

| 问题 | 快速解决 |
|------|---------|
| 容器无法启动 | `docker-compose logs app` 查看错误信息 |
| Ollama 模型拉取超慢 | 等待 1-2 分钟，或检查网络连接 |
| 访问不了 http://localhost:8000 | 确保容器运行：`docker-compose ps` |
| 数据库连接错误 | 检查密码是否匹配 `.env` |
| 磁盘空间不足 | 运行 `docker system prune -a` 清理 |
| 端口被占用 | 改 `docker-compose.yml` 中的端口映射 |

**完整故障排查见：`DOCKER_TROUBLESHOOTING.md`**

---

## 📖 相关文档

部署中遇到的问题可查阅：

1. **首次部署** → `DOCKER_DEPLOYMENT.md`
2. **快速命令** → `DOCKER_CHEATSHEET.md`
3. **故障排除** → `DOCKER_TROUBLESHOOTING.md`
4. **跨机器迁移** → `DOCKER_MIGRATION.md`
5. **完整总结** → `DOCKER_SETUP_COMPLETE.md`

---

## 🎯 部署检查清单

### 部署前
- [ ] Docker 已安装且正常运行
- [ ] 磁盘空间 ≥ 10GB
- [ ] 内存 ≥ 4GB 可用
- [ ] 代码已克隆到本地

### 部署时
- [ ] 运行启动脚本或 `docker-compose up`
- [ ] 等待 10-15 分钟初始化
- [ ] 查看日志确认无错误
- [ ] `docker-compose ps` 显示所有容器 Up

### 部署后
- [ ] 打开 http://localhost:8000 可看到登录页
- [ ] 用测试账户能成功登录
- [ ] API 文档页面 (http://localhost:8000/docs) 可访问
- [ ] 数据库、Ollama 连通性测试通过
- [ ] 所有核心功能（上传照片、AI 功能等）可用

---

## 💡 部署最佳实践

### ✅ DO（推荐做法）
- ✅ 用 Docker 部署（便于迁移）
- ✅ 备份数据库（定期备份）
- ✅ 用强密码（生产环境必须）
- ✅ 监控日志（及时发现问题）
- ✅ 配置 HTTPS（生产环境必须）

### ❌ DON'T（不推荐做法）
- ❌ 不要手动安装依赖（用 Docker）
- ❌ 不要在容器内改配置（用环境变量）
- ❌ 不要暴露 MySQL 端口给互联网（防火墙保护）
- ❌ 不要用 root 密码 `123456`（生产环境）
- ❌ 不要跳过备份步骤

---

## 📞 需要帮助？

1. **查看日志**：
   ```bash
   docker-compose logs -f
   ```

2. **进入容器调试**：
   ```bash
   docker exec -it pet-app bash
   ```

3. **查阅文档**：
   - DOCKER_DEPLOYMENT.md
   - DOCKER_TROUBLESHOOTING.md

4. **测试连通性**：
   ```bash
   # 测试 API
   curl http://localhost:8000

   # 测试 Ollama
   curl http://localhost:11434/api/tags

   # 测试数据库
   docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1"
   ```

---

**现在就可以开始部署了！** 🚀

# Docker 本地部署指南

完整的 Docker + Ollama 本地大模型部署方案，一键启动全栈系统。

## 📋 前提条件

- **Docker Desktop** 已安装并运行
- **Docker Compose** v2.0+ (随 Docker Desktop 附带)
- 磁盘空间：≥ 10GB（Ollama 模型缓存）
- 内存：≥ 4GB 可用

## 🚀 快速启动（3 条命令）

```bash
# 1. 进入项目根目录
cd /path/to/DesignandImplementation

# 2. 启动所有服务（含 Ollama）
docker-compose up --build

# 3. 等待日志显示服务已就绪（见下方"服务初始化"）
# 浏览器打开：http://localhost:8000
```

> 首次启动会拉取镜像 + 模型，耗时 5-15 分钟，网络好的话更快。

---

## 📊 服务组成

| 服务 | 端口 | 说明 | 启动时间 |
|------|------|------|---------|
| **MySQL** | 3306 | 数据库，自动建表初始化 | ~5s |
| **Ollama** | 11434 | LLM 推理引擎 | ~3s |
| **Ollama-Pull** | - | 一次性拉取 qwen:1.8b | ~2-5min |
| **App** | 8000 | FastAPI 后端 + 前端静态页面 | 等 Ollama-Pull 完成后 ~3s |

---

## ✅ 服务初始化流程

启动后日志应该显示这个顺序：

```
mysql        | ... [System] ready for connections.
ollama       | ... Listening on 127.0.0.1:11434
ollama-pull  | [Stage]: Pulling... → Pulling complete
app          | INFO:     Application startup complete
```

**用这个命令检查服务状态**：

```bash
docker-compose ps
```

输出应该显示：

```
NAME           COMMAND                  SERVICE      STATUS
pet-mysql      "docker-entrypoint..."   mysql        Up (healthy)
pet-ollama     "/bin/ollama serve"      ollama       Up (healthy)
pet-app        "uvicorn main:app ..."   app          Up
```

---

## 🔌 测试 API 连接

### 前端已准备好
```bash
curl http://localhost:8000
# 返回 HTML 页面 → 前端加载正常
```

### Ollama 服务就绪
```bash
curl http://localhost:11434/api/tags
# 返回 JSON，models 列表包含 qwen:1.8b
```

### 数据库连通性
```bash
# 在容器内测试（可选）
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1"
```

---

## 🎯 访问地址

- **系统前端**：http://localhost:8000
- **API 文档**：http://localhost:8000/docs
- **Ollama API**：http://localhost:11434

---

## 📝 测试账户

| 角色 | 用户名 | 密码 |
|------|--------|------|
| Owner | owner1 | 123456 |
| Doctor | doctor1 | 123456 |
| Admin | admin | 123456 |

---

## 💾 数据持久化

- **MySQL 数据**：`mysql_data` volume（Docker 管理的存储）
- **Ollama 模型**：`ollama_models` volume（~5GB）
- **上传的宠物照片**：`./pet_health_system/static/`（挂载目录）

**查看 volume：**

```bash
docker volume ls | grep pet
```

---

## 🛑 停止和清理

### 优雅停止（保留数据）
```bash
docker-compose down
```

### 完全清理（重置数据库 + 模型缓存）
```bash
docker-compose down -v
```

### 删除镜像（重新拉取）
```bash
docker-compose down --rmi all
```

---

## 🔧 常见问题

### Q: 容器启动失败，显示 `service_completed_successfully` 错误
**A:** `ollama-pull` 没有拉完模型。查看日志：
```bash
docker-compose logs ollama-pull
```
等待 1-2 分钟后重启 app：
```bash
docker-compose restart app
```

### Q: Ollama 内存占用太高
**A:** 修改 docker-compose.yml 的 `ollama` 服务，添加内存限制：
```yaml
ollama:
  # ... 其他配置
  deploy:
    resources:
      limits:
        memory: 2G
```

### Q: 前端显示但 API 调用失败（CORS/网络错误）
**A:** 检查 app 容器日志：
```bash
docker-compose logs app
```
确保 `OLLAMA_URL=http://ollama:11434/api/generate` 在环境变量里。

### Q: 想用 GPU 加速 Ollama？
**A:** 需要 NVIDIA GPU + nvidia-docker。修改 docker-compose.yml：
```yaml
ollama:
  image: ollama/ollama:latest
  deploy:
    resources:
      reservations:
        devices:
          - driver: nvidia
            count: 1
            capabilities: [gpu]
```

---

## 📦 环境变量配置

如需自定义，编辑 `docker-compose.yml` 的 `environment` 部分：

```yaml
app:
  environment:
    DB_HOST: mysql              # 容器网络内的服务名
    OLLAMA_URL: http://ollama:11434/api/generate  # 容器网络内访问
    OLLAMA_MODEL: qwen:1.8b     # 其他模型: qwen:7b, llama2 等
    # 其他配置见 .env 文件
```

---

## 🎬 开发工作流

### 修改前端代码
```bash
# 不需要重启容器
# 前端已通过 Dockerfile 多阶段编译固化到镜像里
# 如需实时热更新，用本地开发模式：
cd pet-front
npm run dev  # 单独启动前端开发服务器（5173 端口）
# 后端仍用 Docker，通过 CORS 通信
```

### 修改后端代码
```bash
# 重建并启动（自动重新编译）
docker-compose up --build app
```

### 重新拉取新模型
```bash
# 停止当前 ollama-pull
docker-compose down

# 编辑 docker-compose.yml，改模型名：
# entrypoint: ["ollama", "pull", "qwen:7b"]

# 重启（自动重新拉取）
docker-compose up --build
```

---

## 🔍 日志查看

查看特定服务的日志：

```bash
docker-compose logs -f app        # 后端（-f 表示实时跟踪）
docker-compose logs -f ollama     # Ollama 推理服务
docker-compose logs -f mysql      # MySQL 数据库
docker-compose logs -f            # 所有服务
```

---

## 📤 迁移到生产

### 备份数据库
```bash
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > backup.sql
```

### 导出配置
```bash
# 复制 docker-compose.yml 和 Dockerfile 到目标环境
# 如需换模型，编辑 docker-compose.yml 后重启
```

### 跨机器迁移模型缓存
```bash
# 源机器：导出 Ollama 模型
docker run --rm -v ollama_models:/models -v /tmp/ollama-export:/export \
  alpine cp -r /models /export

# 目标机器：导入模型
docker run --rm -v ollama_models:/models -v /tmp/ollama-export/models:/import \
  alpine cp -r /import/* /models
```

---

## 📚 相关文档

- 系统使用指南：[USER_GUIDE.md](./USER_GUIDE.md)
- 实现报告：[FINAL_REPORT.md](./FINAL_REPORT.md)
- 校验记录：[VALIDATION_RECORD.md](./VALIDATION_RECORD.md)

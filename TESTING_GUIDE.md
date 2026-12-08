# 完整测试和运行指南

配置已验证完整 ✅，现在在你的机器上运行和测试。

---

## 🚀 环境准备（5 分钟）

### 1. 安装 Docker

**macOS:**
- 下载 [Docker Desktop for Mac](https://www.docker.com/products/docker-desktop)
- 安装后启动应用

**Windows:**
- 下载 [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop)
- 安装后重启电脑

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get update
sudo apt-get install docker.io docker-compose
sudo usermod -aG docker $USER
newgrp docker
```

### 2. 验证安装

```bash
docker --version
docker-compose --version
docker ps
```

应该看到版本号，无错误。

---

## 🎯 第一次启动（15 分钟）

### macOS / Linux

```bash
cd /path/to/DesignandImplementation

# 给脚本执行权限
chmod +x docker-start.sh

# 运行启动脚本
./docker-start.sh
```

### Windows

```bash
cd C:\path\to\DesignandImplementation
docker-start.bat
```

### 查看启动进度

在启动脚本运行期间，会看到这样的日志：

```
📦 启动所有服务...

Creating network "designandimplementation_default" with the default driver
Pulling mysql (mysql:8.0)...
...
Creating pet-mysql ... done
Creating pet-ollama ... done
Creating pet-ollama-pull ... done
Creating pet-app ... done

Attaching to pet-mysql, pet-ollama, pet-ollama-pull, pet-app
pet-mysql  | 2024-01-15 10:00:00+00:00 [System] [MY-010116] ...
pet-ollama | time=2024-01-15T10:00:05.123Z level=INFO ...
pet-ollama-pull | Pulling... ████████████████████████ 100%
pet-app    | INFO:     Application startup complete
```

---

## ⏳ 等待初始化

| 阶段 | 耗时 | 标志 |
|------|------|------|
| 拉取镜像 | 2-3 min | 显示镜像名 |
| MySQL 启动 | 1 min | `ready for connections` |
| Ollama 启动 | 1 min | `Listening on 127.0.0.1:11434` |
| 模型拉取 | 5-10 min | `Pulling complete` 或 `100%` |
| 应用启动 | 1 min | `Application startup complete` |

**总计：10-15 分钟**

如果你看到这些日志，说明成功了：

```
✅ 系统启动完成
🌐 访问地址：http://localhost:8000
```

---

## 📖 等待期间可以做什么

1. **阅读文档**
   ```
   DOCKER_DEPLOYMENT.md       # 部署细节
   DOCKER_CHEATSHEET.md       # 命令速查
   SELF_DEPLOY_GUIDE.md       # 部署指南
   ```

2. **查看启动详情**
   ```bash
   # 在另一个终端查看日志
   docker-compose logs -f

   # 只看 Ollama 拉取进度
   docker-compose logs -f ollama-pull
   ```

3. **检查系统状态**
   ```bash
   docker-compose ps
   ```

---

## ✅ 启动完成后的验证

### 1️⃣ 打开前端

在浏览器打开：**http://localhost:8000**

应该看到登录页面，界面包含：
- 左上角：宠物系统 Logo
- 中央：用户名/密码输入框
- 底部：忘记密码链接

### 2️⃣ 测试数据库连接

```bash
# 在新终端运行
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT COUNT(*) FROM pet_health_system.user"
```

应该返回：
```
+----------+
| COUNT(*) |
+----------+
|        3 |
+----------+
```

### 3️⃣ 测试 Ollama 服务

```bash
curl http://localhost:11434/api/tags
```

应该返回 JSON，包含：
```json
{
  "models": [
    {
      "name": "qwen:1.8b",
      ...
    }
  ]
}
```

### 4️⃣ 查看 API 文档

在浏览器打开：**http://localhost:8000/docs**

应该看到 Swagger UI，列出所有 API 端点。

---

## 🧪 功能测试流程

### 测试 1：用户登录

**步骤：**
1. 打开 http://localhost:8000
2. 输入用户名：`owner1`
3. 输入密码：`123456`
4. 点击登录

**预期结果：**
- ✅ 登录成功
- ✅ 进入仪表板页面
- ✅ 左侧菜单显示

**如果登录失败：**
```bash
# 查看应用日志
docker-compose logs -f app | grep -i "owner1\|auth\|login"
```

### 测试 2：宠物管理

**步骤：**
1. 登录后进入"宠物列表"
2. 点击"新增宠物"
3. 填写宠物信息（名字、品种等）
4. 上传宠物照片
5. 保存

**预期结果：**
- ✅ 新宠物出现在列表
- ✅ 照片正确显示
- ✅ 信息保存到数据库

**验证数据库：**
```bash
docker exec pet-mysql mysql -uroot -p123456 pet_health_system -e "SELECT name, breed FROM pet LIMIT 5"
```

### 测试 3：AI 助手（需要 Ollama）

**步骤：**
1. 登录后进入"智能助手"
2. 输入问题：`我的宠物皮肤过敏怎么办？`
3. 点击发送

**预期结果：**
- ✅ 助手给出回答
- ✅ 响应时间 2-5 秒
- ✅ 回答内容合理

**如果没有回答：**
```bash
# 检查 Ollama 是否正常
curl http://localhost:11434/api/generate \
  -d '{"model":"qwen:1.8b","prompt":"你好","stream":false}'
```

### 测试 4：疫苗提醒

**步骤：**
1. 进入"疫苗管理"
2. 添加疫苗记录
3. 设置提醒日期
4. 检查日志中是否有提醒生成

**预期结果：**
- ✅ 疫苗记录保存
- ✅ 提醒被创建
- ✅ 日志中有记录

**查看提醒日志：**
```bash
docker-compose logs app | grep -i "vaccine\|reminder"
```

### 测试 5：权限控制

**步骤：**
1. 用 `owner1` 登录，查看自己的宠物
2. 登出后用 `doctor1` 登录
3. 尝试生成接诊码
4. 用 owner1 登录接诊

**预期结果：**
- ✅ owner1 只能看自己的宠物
- ✅ doctor1 能生成接诊码
- ✅ 权限隔离生效

---

## 🔍 故障排查

### 问题 1：登录失败

```bash
# 查看数据库中的用户
docker exec pet-mysql mysql -uroot -p123456 pet_health_system -e "SELECT username FROM user"

# 查看应用日志中的认证错误
docker-compose logs app | grep -i "auth\|password\|fail"
```

### 问题 2：上传照片失败

```bash
# 检查文件权限
ls -l pet_health_system/static/

# 查看上传日志
docker-compose logs app | grep -i "upload\|file\|photo"
```

### 问题 3：AI 助手无响应

```bash
# 检查 Ollama 日志
docker-compose logs ollama

# 测试 Ollama 直接调用
curl http://localhost:11434/api/generate \
  -d '{"model":"qwen:1.8b","prompt":"test"}'

# 检查应用能否连接 Ollama
docker exec pet-app curl http://ollama:11434/api/tags
```

### 问题 4：数据库查询缓慢

```bash
# 检查 MySQL 状态
docker exec pet-mysql mysql -uroot -p123456 -e "SHOW PROCESSLIST"

# 查看容器资源使用
docker stats pet-mysql
```

---

## 📊 性能基准

正常情况下的性能指标：

| 操作 | 响应时间 | 预期 |
|------|---------|------|
| 页面加载 | < 2s | ✅ |
| 登录 | < 1s | ✅ |
| 列表查询 | < 1s | ✅ |
| AI 回答 | 2-5s | ✅ |
| 文件上传 | < 3s | ✅ |

如果显著超过这些时间，检查：
```bash
# 查看容器资源使用
docker stats

# 查看网络延迟
docker exec pet-app ping ollama
```

---

## 📝 完整测试清单

### 系统启动
- [ ] Docker 已启动
- [ ] 脚本运行无错误
- [ ] `docker-compose ps` 显示 4 个容器都是 Up
- [ ] 日志中有 "Application startup complete"

### 网络连通性
- [ ] 能打开 http://localhost:8000
- [ ] 能打开 http://localhost:8000/docs
- [ ] API 文档正常显示

### 数据库
- [ ] 能用 mysql 命令连接
- [ ] 能查询用户表
- [ ] 初始数据存在（3 个用户）

### 认证和授权
- [ ] owner1 能登录
- [ ] doctor1 能登录
- [ ] admin 能登录
- [ ] 错误密码无法登录

### 核心功能
- [ ] 能查看宠物列表
- [ ] 能添加新宠物
- [ ] 能上传宠物照片
- [ ] 能查看疫苗管理
- [ ] 能进入 AI 助手

### AI 功能（Ollama）
- [ ] Ollama 容器运行中
- [ ] qwen:1.8b 模型已加载
- [ ] AI 助手能回复问题
- [ ] 响应时间合理（< 10s）

### 数据持久化
- [ ] 添加数据后关闭容器
- [ ] 重新启动：`docker-compose up -d`
- [ ] 数据仍然存在

---

## 🛑 停止和清理

### 正常停止（保留数据）

```bash
# 停止但不删除容器
docker-compose stop

# 重新启动
docker-compose start
```

### 完全停止（删除容器，保留数据）

```bash
docker-compose down
```

### 彻底清理（删除一切）⚠️

```bash
# 删除容器、卷、镜像（包括所有数据）
docker-compose down -v
docker system prune -a
```

---

## 💾 备份和还原

### 备份数据库

```bash
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > backup_$(date +%Y%m%d_%H%M%S).sql
```

### 备份上传的照片

```bash
tar -czf photos_backup_$(date +%Y%m%d_%H%M%S).tar.gz pet_health_system/static/
```

### 还原数据库

```bash
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < backup_20240115_100000.sql
```

---

## 📞 遇到问题怎么办

### 第 1 步：查看日志

```bash
# 查看所有日志
docker-compose logs

# 查看特定服务
docker-compose logs app
docker-compose logs mysql
docker-compose logs ollama
```

### 第 2 步：检查容器状态

```bash
docker-compose ps
docker stats
```

### 第 3 步：测试连通性

```bash
# 测试 API
curl http://localhost:8000/docs

# 测试 MySQL
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1"

# 测试 Ollama
curl http://localhost:11434/api/tags
```

### 第 4 步：查阅文档

- `DOCKER_TROUBLESHOOTING.md` - 常见问题解决
- `DOCKER_CHEATSHEET.md` - 命令参考
- `SELF_DEPLOY_GUIDE.md` - 部署指南

### 第 5 步：重启

```bash
docker-compose restart
```

---

## ✨ 祝你测试顺利！

现在就可以在你的机器上运行了。

**快速总结：**
1. 安装 Docker
2. 运行 `./docker-start.sh` 或 `docker-start.bat`
3. 等待 10-15 分钟
4. 打开 http://localhost:8000
5. 用 owner1/123456 登录

如有任何问题，查阅相应文档或检查日志。

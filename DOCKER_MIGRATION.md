# Docker 迁移指南

完整的部署和迁移方案。

---

## 📦 环境迁移矩阵

| 从 \ 到 | 本地开发 | Docker 本地 | 生产 Linux | 云平台 |
|--------|--------|-----------|----------|--------|
| 本地开发 | ✅ | 见下 | 📦 | 📦 |
| Docker 本地 | ✅ | ✅ | ✅ | ✅ |
| 生产环境 | ❌ | 📦 | ✅ | ✅ |

✅ = 无数据丢失  
📦 = 需要备份  
❌ = 不可逆

---

## 🔄 本地开发 → Docker 本地

**目标**：将本地手动运行的系统转换为 Docker

### 1. 备份现有数据

```bash
# 在本地 MySQL 上执行
mysqldump -uroot -p123456 pet_health_system > backup_local.sql
```

### 2. 停止本地服务

```bash
# 停止本地 MySQL 和后端进程
# macOS/Linux: kill MySQL 进程或用 XAMPP 关闭
# Windows: 停止 MySQL 服务或 XAMPP
```

### 3. 启动 Docker 并导入数据

```bash
# 启动 Docker 服务
docker-compose up -d

# 等待 MySQL 初始化完成（查看日志）
docker-compose logs mysql | grep "ready for connections"

# 导入备份
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < backup_local.sql

# 验证数据
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT COUNT(*) FROM pet_health_system.user"
```

### 4. 测试

```bash
# 访问 http://localhost:8000
# 用本地的测试账户登录
# 检查所有宠物、疫苗、记录是否完整
```

---

## 💾 Docker 本地 → 生产 Linux

**目标**：部署到服务器，便于长期运行和访问

### 前置条件

- 服务器已安装 Docker 和 Docker Compose
- SSH 访问权限
- 域名或公网 IP

### 1. 准备生产配置

```bash
# 在本地生成强密码
openssl rand -base64 32  # 数据库密码
openssl rand -base64 32  # JWT Secret

# 复制配置文件到服务器
scp -r DesignandImplementation/ user@server:/home/user/
```

### 2. 配置生产环境

```bash
# SSH 登录服务器
ssh user@server

# 进入项目目录
cd /home/user/DesignandImplementation

# 创建 .env.prod 文件（包含强密码）
cat > .env.prod << 'EOF'
DB_HOST=mysql
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_strong_password_here
DB_NAME=pet_health_system
JWT_SECRET=your_strong_jwt_secret
OLLAMA_MODEL=qwen:7b
EOF

# 创建 Ollama 模型目录（可选，加速首次拉取）
mkdir -p /var/lib/docker/volumes/ollama_models/_data
```

### 3. 构建并启动

```bash
# 方式 1: 直接启动（首次较慢）
docker-compose --env-file .env.prod up -d

# 方式 2: 预先构建镜像（推荐）
docker build -t pet-health-system:latest .
docker-compose --env-file .env.prod -f docker-compose.prod.yml up -d
```

### 4. 配置反向代理（Nginx）

```bash
# 安装 Nginx
sudo apt-get install nginx

# 编辑 Nginx 配置
sudo nano /etc/nginx/sites-available/pet-health

# 内容示例：
upstream app {
    server localhost:8000;
}

server {
    listen 80;
    server_name yourdomain.com;

    location / {
        proxy_pass http://app;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}

# 启用并测试
sudo ln -s /etc/nginx/sites-available/pet-health /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 5. 配置 HTTPS（Let's Encrypt）

```bash
# 安装 Certbot
sudo apt-get install certbot python3-certbot-nginx

# 自动配置 HTTPS
sudo certbot --nginx -d yourdomain.com

# 自动续期
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

### 6. 备份策略

```bash
# 创建每日备份脚本
cat > /home/user/backup.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/home/user/backups"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# 备份数据库
docker exec pet-mysql mysqldump -uroot -p$DB_PASSWORD pet_health_system > $BACKUP_DIR/db_$DATE.sql

# 备份上传的照片
tar -czf $BACKUP_DIR/photos_$DATE.tar.gz ./pet_health_system/static/

# 保留最近 30 天的备份
find $BACKUP_DIR -mtime +30 -delete
EOF

chmod +x /home/user/backup.sh

# 添加 cron 任务（每日 02:00 备份）
crontab -e
# 添加: 0 2 * * * /home/user/backup.sh
```

### 7. 监控和日志

```bash
# 查看实时日志
docker-compose logs -f

# 导出日志到文件
docker-compose logs > /var/log/pet-health/system.log

# 设置日志轮转
cat > /etc/logrotate.d/pet-health << 'EOF'
/var/log/pet-health/*.log {
    daily
    rotate 7
    compress
    delaycompress
    notifempty
}
EOF
```

---

## 🌐 Docker 本地 → 云平台

### AWS ECS / EC2

```bash
# 1. 创建 ECR 仓库
aws ecr create-repository --repository-name pet-health-system

# 2. 构建并推送镜像
docker build -t pet-health-system:latest .
docker tag pet-health-system:latest <aws_account>.dkr.ecr.<region>.amazonaws.com/pet-health-system:latest
docker push <aws_account>.dkr.ecr.<region>.amazonaws.com/pet-health-system:latest

# 3. 在 ECS 中创建任务定义，引用镜像
# 4. 创建 RDS MySQL 实例，更新环境变量
# 5. 在 Load Balancer 后启动容器
```

### Google Cloud Run / GKE

```bash
# 1. 构建并推送到 Container Registry
gcloud builds submit --tag gcr.io/<project>/pet-health-system

# 2. 部署到 Cloud Run
gcloud run deploy pet-health-system \
  --image gcr.io/<project>/pet-health-system \
  --platform managed \
  --region us-central1 \
  --set-env-vars DB_HOST=<cloud_sql_ip>,...

# 3. 或部署到 GKE
kubectl create deployment pet-health-system \
  --image=gcr.io/<project>/pet-health-system
```

### 阿里云 ACR / ECS

```bash
# 1. 登录并推送镜像
docker login --username=<username> registry.cn-hangzhou.aliyuncs.com
docker tag pet-health-system:latest registry.cn-hangzhou.aliyuncs.com/namespace/pet-health-system:latest
docker push registry.cn-hangzhou.aliyuncs.com/namespace/pet-health-system:latest

# 2. 在阿里云容器服务创建应用并关联 RDS
```

---

## 📊 不同模型的迁移

### 1. 从 `qwen:1.8b` 更新到 `qwen:7b`

**警告**：7B 模型需要 ~8GB 内存，精度更高

```bash
# 步骤 1: 编辑 docker-compose.yml
# 改 entrypoint: ["ollama", "pull", "qwen:7b"]

# 步骤 2: 清理旧模型（可选）
docker volume rm $(docker volume ls -q | grep ollama)

# 步骤 3: 重新拉取新模型
docker-compose down
docker-compose up

# 预计耗时：5-10 分钟（取决于网络）
```

### 2. 切换到其他模型

| 模型 | 大小 | 内存需求 | 特点 |
|------|------|---------|------|
| `tinyllama` | 274MB | 512MB | 最快，最小 |
| `mistral` | 4.1GB | 4GB | 平衡 |
| `llama2` | 3.8GB | 4GB | 通用 |
| `qwen:1.8b` | 5GB | 2GB | 中文优化 |
| `qwen:7b` | 15GB | 8GB | 高精度 |
| `neural-chat` | 4.1GB | 4GB | 对话优化 |

```bash
# 快速切换到 mistral（推荐）
sed -i 's/qwen:1.8b/mistral/g' docker-compose.yml
docker-compose down -v
docker-compose up
```

### 3. 量化模型（节省空间）

```bash
# 使用量化版本（精度略低，但速度快、内存少）
# 编辑 docker-compose.yml:
entrypoint: ["ollama", "pull", "qwen:1.8b-q4_0"]

# 模型大小：5GB → 1.5GB
# 速度：更快
# 精度：略低
```

---

## 🔀 跨机器迁移整个系统

### 源机器（当前）

```bash
# 1. 备份数据库
docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > db_backup.sql

# 2. 备份照片
tar -czf photos_backup.tar.gz ./pet_health_system/static/

# 3. 导出 Ollama 模型（可选，加速启动）
docker run --rm -v ollama_models:/models -v /tmp/export:/export \
  alpine cp -r /models /export
tar -czf ollama_models.tar.gz /tmp/export/models/

# 4. 导出项目配置
tar -czf config.tar.gz docker-compose.yml .env* 

# 5. 传输到目标机器
scp db_backup.sql photos_backup.tar.gz ollama_models.tar.gz config.tar.gz user@target:/tmp/
```

### 目标机器（新）

```bash
# 1. 解压配置
cd /path/to/project
tar -xzf /tmp/config.tar.gz

# 2. 恢复数据库
docker-compose up -d mysql
sleep 30  # 等待 MySQL 启动
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < /tmp/db_backup.sql

# 3. 恢复照片
tar -xzf /tmp/photos_backup.tar.gz

# 4. 恢复 Ollama 模型（可选，加快启动）
docker volume create ollama_models
docker run --rm -v ollama_models:/models -v /tmp/import:/import \
  alpine cp -r /import/models/* /models/

# 5. 启动所有服务
docker-compose up -d

# 6. 验证
docker-compose ps
curl http://localhost:8000
```

---

## ✅ 迁移检查清单

迁移前：
- [ ] 备份所有数据库
- [ ] 备份所有上传的文件
- [ ] 记录当前环境变量和配置
- [ ] 测试备份的恢复

迁移中：
- [ ] 关闭旧系统（防止数据冲突）
- [ ] 导入数据到新环境
- [ ] 验证数据完整性
- [ ] 测试所有关键功能

迁移后：
- [ ] 检查数据库连接
- [ ] 测试 AI 功能（Ollama）
- [ ] 检查文件上传
- [ ] 运行自动化测试
- [ ] 用户测试和反馈
- [ ] 监控性能和日志

---

## 🆘 回滚计划

如果迁移失败：

```bash
# 恢复到备份（假设旧系统仍在运行）
docker exec -i pet-mysql mysql -uroot -p123456 pet_health_system < backup_before_migration.sql

# 或者用快照（如使用云平台）
aws ec2 create-image --instance-id i-xxx --name pre-migration-backup

# 重新启动旧系统
docker-compose down
# 切换到旧的 docker-compose.yml
docker-compose -f docker-compose.old.yml up -d
```


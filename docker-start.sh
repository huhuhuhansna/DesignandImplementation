#!/bin/bash
# Docker 一键启动脚本

set -e

echo "🐳 宠物健康档案系统 - Docker 启动"
echo "=================================="

# 颜色输出
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker 未安装或不在 PATH 中${NC}"
    echo "请从 https://www.docker.com/products/docker-desktop 下载安装"
    exit 1
fi

if ! docker ps &> /dev/null; then
    echo -e "${RED}❌ Docker 未运行或权限不足${NC}"
    echo "请启动 Docker Desktop，或检查权限"
    exit 1
fi

# 检查 Docker Compose
if ! docker-compose --version &> /dev/null; then
    echo -e "${RED}❌ Docker Compose 未安装${NC}"
    echo "Docker Desktop 自带 Docker Compose，请更新"
    exit 1
fi

echo -e "${GREEN}✅ Docker 环境检查通过${NC}"
echo ""

# 启动服务
echo "📦 启动所有服务..."
docker-compose up --build

# 启动成功提示
echo ""
echo -e "${GREEN}=================================="
echo "✅ 系统启动完成"
echo "==================================${NC}"
echo ""
echo "🌐 访问地址："
echo "   系统入口：http://localhost:8000"
echo "   API 文档：http://localhost:8000/docs"
echo ""
echo "📝 测试账户："
echo "   Owner: owner1 / 123456"
echo "   Doctor: doctor1 / 123456"
echo "   Admin: admin / 123456"
echo ""
echo "📊 服务状态：docker-compose ps"
echo "📜 查看日志：docker-compose logs -f"
echo "🛑 停止服务：Ctrl+C"
echo ""

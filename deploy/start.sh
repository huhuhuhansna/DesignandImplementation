#!/bin/bash
# 快速启动脚本

echo "=== 宠物健康档案系统 v2 启动 ==="

# 1. 构建前端，后端启动时会检查构建目录
echo "1. 构建前端..."
cd "$(dirname "$0")/../pet-front" || exit 1
npm ci && npm run build:serve || exit 1

# 2. 后端启动
echo "2. 启动后端..."
cd ../pet_health_system || exit 1
source venv/Scripts/activate || exit 1
python -m uvicorn main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

# 3. 访问提示
echo ""
echo "✅ 系统启动完成"
echo "🌐 访问地址：http://localhost:8000"
echo ""
echo "📝 测试账户："
echo "   Owner: owner1 / 123456"
echo "   Doctor: doctor1 / 123456"
echo "   Admin: admin / 123456"
echo ""
echo "📚 API 文档：http://localhost:8000/docs"
echo ""
echo "按 Ctrl+C 停止服务"

wait $BACKEND_PID

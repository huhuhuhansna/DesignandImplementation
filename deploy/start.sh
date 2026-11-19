#!/bin/bash
# 快速启动脚本

echo "=== 宠物健康档案系统 v2 启动 ==="

# 1. 后端启动
echo "1. 启动后端..."
cd pet_health_system
source venv/Scripts/activate
python main.py &
BACKEND_PID=$!
sleep 3

# 2. 前端构建
echo "2. 构建前端..."
cd ../pet-front
npm install three@r128 > /dev/null 2>&1
npm run build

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

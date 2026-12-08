#!/usr/bin/env bash
# ============================================================
# 宠物健康档案系统 —— 一键部署脚本
# 用法：
#   ./deploy.sh start      启动所有服务
#   ./deploy.sh stop       停止并清理容器（保留数据卷）
#   ./deploy.sh restart    重启（不重建）
#   ./deploy.sh rebuild    重建镜像 + 重启
#   ./deploy.sh status     看服务状态
#   ./deploy.sh logs [svc] 看日志（默认 app）
#   ./deploy.sh clean      ⚠️ 连数据卷一起清掉（删数据库！）
#
# 可选：加 --nginx 参数启动 Nginx 反代层
#   ./deploy.sh start --nginx
# ============================================================

set -e

cd "$(dirname "$0")"

COMPOSE="docker compose"
PROFILES=""

# 解析参数
ACTION="${1:-}"
shift || true
for arg in "$@"; do
    case "$arg" in
        --nginx) PROFILES="--profile nginx" ;;
    esac
done

# 如果没有 .env，从示例复制一份
if [ ! -f .env ]; then
    echo "📋 首次部署，从 .env.example 复制一份 .env"
    cp .env.example .env
    echo "   👉 请编辑 .env 修改 DB_PASSWORD / JWT_SECRET 等敏感信息"
fi

case "$ACTION" in
    start|up|"")
        echo "🚀 启动服务 $PROFILES ..."
        $COMPOSE $PROFILES up -d --build
        echo ""
        echo "✅ 启动完成，等服务就绪后浏览器访问："
        echo "   http://localhost:${APP_PORT:-8000} （直连）"
        if [[ "$PROFILES" == *nginx* ]]; then
            echo "   http://localhost:${NGINX_PORT:-80}   （经 Nginx 反代）"
        fi
        echo ""
        echo "   默认账号见 pet_health_system/init.sql"
        ;;

    stop|down)
        echo "🛑 停止服务（保留数据卷）..."
        $COMPOSE $PROFILES down
        echo "✅ 已停止，数据卷未删除（mysql_data / ollama_models）"
        ;;

    restart)
        echo "🔄 重启..."
        $COMPOSE $PROFILES restart
        ;;

    rebuild)
        echo "🏗️  重新构建镜像 + 启动..."
        $COMPOSE $PROFILES down
        $COMPOSE $PROFILES up -d --build --force-recreate
        echo "✅ 重建完成"
        ;;

    status|ps)
        $COMPOSE $PROFILES ps
        echo ""
        echo "💚 健康检查："
        for svc in mysql ollama app; do
            health=$($COMPOSE $PROFILES ps $svc --format json 2>/dev/null | grep -o '"Health":"[^"]*"' | cut -d'"' -f4 || echo "unknown")
            printf "   %-12s -> %s\n" "$svc" "$health"
        done
        ;;

    logs)
        SVC="${1:-app}"
        $COMPOSE $PROFILES logs -f --tail 200 "$SVC"
        ;;

    clean)
        echo "⚠️  这会删除所有容器和数据卷（数据库、模型缓存全没了）"
        read -rp "确认输入 yes: " confirm
        if [ "$confirm" = "yes" ]; then
            $COMPOSE $PROFILES down -v
            echo "🗑️  已清理"
        else
            echo "已取消"
        fi
        ;;

    *)
        echo "用法: $0 {start|stop|restart|rebuild|status|logs|clean} [--nginx]"
        exit 1
        ;;
esac

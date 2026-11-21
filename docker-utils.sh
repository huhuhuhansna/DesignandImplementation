#!/bin/bash
# Docker 管理工具脚本

usage() {
    cat << EOF
宠物健康档案系统 - Docker 管理工具

用法: ./docker-utils.sh <command>

常用命令：
  start              启动所有服务（含构建）
  stop               停止所有服务
  restart            重启所有服务
  logs [service]     查看日志（service 可选：app/mysql/ollama）
  ps                 查看服务状态
  clean              停止并清理所有数据
  backup             备份数据库到 backup.sql
  test-api           测试 API 连接
  test-ollama        测试 Ollama 服务
  test-db            测试数据库连接

例子：
  ./docker-utils.sh start
  ./docker-utils.sh logs app
  ./docker-utils.sh backup

EOF
    exit 1
}

# 颜色输出函数
print_status() {
    echo "ℹ️  $1"
}

print_success() {
    echo "✅ $1"
}

print_error() {
    echo "❌ $1"
}

# 检查 Docker 运行
check_docker() {
    if ! docker ps &> /dev/null; then
        print_error "Docker 未运行或权限不足"
        exit 1
    fi
}

# 启动服务
start() {
    check_docker
    print_status "启动所有服务..."
    docker-compose up --build
}

# 停止服务
stop() {
    check_docker
    print_status "停止所有服务..."
    docker-compose stop
    print_success "已停止"
}

# 重启服务
restart() {
    check_docker
    print_status "重启所有服务..."
    docker-compose restart
    print_success "已重启"
}

# 查看日志
logs() {
    check_docker
    local service=$1
    if [ -z "$service" ]; then
        docker-compose logs -f
    else
        docker-compose logs -f "$service"
    fi
}

# 查看服务状态
ps_services() {
    check_docker
    docker-compose ps
}

# 完全清理
clean() {
    check_docker
    read -p "确定要删除所有容器和数据卷吗？(y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_status "停止并删除容器..."
        docker-compose down -v
        print_success "已清理"
    else
        print_error "操作已取消"
    fi
}

# 备份数据库
backup() {
    check_docker

    # 检查 MySQL 容器是否运行
    if ! docker ps | grep -q pet-mysql; then
        print_error "MySQL 容器未运行，请先启动服务"
        exit 1
    fi

    local timestamp=$(date +%Y%m%d_%H%M%S)
    local backup_file="backup_${timestamp}.sql"

    print_status "备份数据库到 $backup_file..."
    docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > "$backup_file"

    local file_size=$(du -h "$backup_file" | cut -f1)
    print_success "备份完成，文件大小：$file_size"
}

# 测试 API
test_api() {
    print_status "测试 API 连接..."
    if curl -s http://localhost:8000 > /dev/null; then
        print_success "API 可访问（http://localhost:8000）"
    else
        print_error "API 无法访问，请检查服务是否启动"
        exit 1
    fi
}

# 测试 Ollama
test_ollama() {
    print_status "测试 Ollama 服务..."
    if curl -s http://localhost:11434/api/tags > /dev/null; then
        print_success "Ollama 可访问（http://localhost:11434）"
        echo ""
        print_status "已加载的模型："
        curl -s http://localhost:11434/api/tags | grep -o '"name":"[^"]*"' | cut -d'"' -f4
    else
        print_error "Ollama 无法访问，请检查服务是否启动"
        exit 1
    fi
}

# 测试数据库
test_db() {
    check_docker

    # 检查 MySQL 容器是否运行
    if ! docker ps | grep -q pet-mysql; then
        print_error "MySQL 容器未运行，请先启动服务"
        exit 1
    fi

    print_status "测试数据库连接..."
    if docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1" > /dev/null 2>&1; then
        print_success "数据库连接正常"
    else
        print_error "数据库连接失败"
        exit 1
    fi
}

# 主逻辑
if [ $# -eq 0 ]; then
    usage
fi

case "$1" in
    start)
        start
        ;;
    stop)
        stop
        ;;
    restart)
        restart
        ;;
    logs)
        logs "$2"
        ;;
    ps)
        ps_services
        ;;
    clean)
        clean
        ;;
    backup)
        backup
        ;;
    test-api)
        test_api
        ;;
    test-ollama)
        test_ollama
        ;;
    test-db)
        test_db
        ;;
    *)
        print_error "未知命令：$1"
        echo ""
        usage
        ;;
esac

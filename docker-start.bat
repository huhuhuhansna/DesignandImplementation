@echo off
REM Docker 一键启动脚本（Windows）

setlocal enabledelayedexpansion

echo 🐳 宠物健康档案系统 - Docker 启动
echo ==================================

REM 检查 Docker
docker --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker 未安装或不在 PATH 中
    echo 请从 https://www.docker.com/products/docker-desktop 下载安装
    pause
    exit /b 1
)

echo ✅ Docker 环境检查通过
echo.

REM 检查 docker-compose
docker-compose --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Docker Compose 未安装
    echo Docker Desktop 自带 Docker Compose，请更新
    pause
    exit /b 1
)

echo 📦 启动所有服务...
echo.
docker-compose up --build

echo.
echo ==================================
echo ✅ 系统启动完成
echo ==================================
echo.
echo 🌐 访问地址：
echo    系统入口：http://localhost:8000
echo    API 文档：http://localhost:8000/docs
echo.
echo 📝 测试账户：
echo    Owner: owner1 / 123456
echo    Doctor: doctor1 / 123456
echo    Admin: admin / 123456
echo.
echo 📊 服务状态：docker-compose ps
echo 📜 查看日志：docker-compose logs -f
echo 🛑 停止服务：Ctrl+C
echo.
pause

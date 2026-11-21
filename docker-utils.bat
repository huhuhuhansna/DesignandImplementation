@echo off
REM Docker 管理工具脚本（Windows）

setlocal enabledelayedexpansion

if "%1"=="" goto usage

set command=%1
set arg2=%2

goto %command%

:start
echo 📦 启动所有服务...
docker-compose up --build
goto end

:stop
echo 🛑 停止所有服务...
docker-compose stop
echo ✅ 已停止
goto end

:restart
echo 🔄 重启所有服务...
docker-compose restart
echo ✅ 已重启
goto end

:logs
if "%arg2%"=="" (
    docker-compose logs -f
) else (
    docker-compose logs -f %arg2%
)
goto end

:ps
docker-compose ps
goto end

:clean
setlocal enabledelayedexpansion
set /p confirm="确定要删除所有容器和数据卷吗？(y/N): "
if /i "!confirm!"=="y" (
    echo 📦 停止并删除容器...
    docker-compose down -v
    echo ✅ 已清理
) else (
    echo ❌ 操作已取消
)
goto end

:backup
REM 检查 MySQL 容器
docker ps | findstr pet-mysql >nul
if errorlevel 1 (
    echo ❌ MySQL 容器未运行，请先启动服务
    exit /b 1
)

echo 📦 备份数据库...
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set datestamp=%%c%%a%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set timestamp=%%a%%b)
set backup_file=backup_%datestamp%_%timestamp%.sql

docker exec pet-mysql mysqldump -uroot -p123456 pet_health_system > %backup_file%
echo ✅ 备份完成：%backup_file%
goto end

:test-api
echo ℹ️  测试 API 连接...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:8000' -ErrorAction Stop; Write-Host '✅ API 可访问（http://localhost:8000）' } catch { Write-Host '❌ API 无法访问' }"
goto end

:test-ollama
echo ℹ️  测试 Ollama 服务...
powershell -Command "try { $r = Invoke-WebRequest -Uri 'http://localhost:11434/api/tags' -ErrorAction Stop; Write-Host '✅ Ollama 可访问（http://localhost:11434）' } catch { Write-Host '❌ Ollama 无法访问' }"
goto end

:test-db
docker ps | findstr pet-mysql >nul
if errorlevel 1 (
    echo ❌ MySQL 容器未运行，请先启动服务
    exit /b 1
)

echo ℹ️  测试数据库连接...
docker exec pet-mysql mysql -uroot -p123456 -e "SELECT 1" >nul 2>&1
if errorlevel 1 (
    echo ❌ 数据库连接失败
    exit /b 1
) else (
    echo ✅ 数据库连接正常
)
goto end

:usage
echo 宠物健康档案系统 - Docker 管理工具
echo.
echo 用法: docker-utils.bat [command]
echo.
echo 常用命令：
echo   start              启动所有服务（含构建）
echo   stop               停止所有服务
echo   restart            重启所有服务
echo   logs [service]     查看日志（service 可选：app/mysql/ollama）
echo   ps                 查看服务状态
echo   clean              停止并清理所有数据
echo   backup             备份数据库到 backup_YYYYMMDD_HHMM.sql
echo   test-api           测试 API 连接
echo   test-ollama        测试 Ollama 服务
echo   test-db            测试数据库连接
echo.
echo 例子：
echo   docker-utils.bat start
echo   docker-utils.bat logs app
echo   docker-utils.bat backup

:end

@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

rem 便携版目录约定：
rem   deploy\portable\mysql\    MySQL 8.0 ZIP 版解压后改名成 mysql
rem   deploy\portable\ollama\   Ollama 安装目录整个拷过来
rem   deploy\portable\python\   可选，嵌入式 python，没有就用系统 python

set MYSQL_BIN=%~dp0mysql\bin
set MYSQL_DATA=%~dp0mysql\data
set ROOT_PWD=123456
set SQL=%~dp0..\..\pet_health_system\init.sql
set DEMO=%~dp0..\..\pet_health_system\demo_data.sql

if not exist "%MYSQL_BIN%\mysqld.exe" (
  echo [错误] 没找到 mysql\bin\mysqld.exe
  echo 请把 MySQL 8.0 的 ZIP 版解压到 deploy\portable\mysql 目录
  pause
  exit /b 1
)

if not exist "%SQL%" (
  echo [错误] 找不到 init.sql: %SQL%
  pause
  exit /b 1
)

if exist "%MYSQL_DATA%" (
  echo 数据目录已存在。请使用 02-启动系统.bat 启动已有数据库。
  pause
  exit /b 1
)

echo 正在初始化数据目录，几十秒...
"%MYSQL_BIN%\mysqld.exe" --no-defaults --initialize-insecure --basedir="%~dp0mysql" --datadir="%MYSQL_DATA%" --console
if errorlevel 1 (
  echo 初始化失败，看看上面的日志
  pause
  exit /b 1
)

echo 启动 MySQL...
start "pet-mysql" /min "%MYSQL_BIN%\mysqld.exe" --no-defaults --basedir="%~dp0mysql" --datadir="%MYSQL_DATA%" --port=3306 --console

set /a n=0
:waitdb
timeout /t 2 >nul
"%MYSQL_BIN%\mysqladmin.exe" --no-defaults -u root --skip-password ping >nul 2>&1
if not errorlevel 1 goto ready
set /a n+=1
if %n% geq 30 (
  echo MySQL 启动超时，3306 端口可能被别的程序占着
  pause
  exit /b 1
)
goto waitdb

:ready
echo 设置 root 密码并导入数据库...
"%MYSQL_BIN%\mysql.exe" --no-defaults -u root --skip-password -e "ALTER USER 'root'@'localhost' IDENTIFIED BY '%ROOT_PWD%';"
"%MYSQL_BIN%\mysql.exe" --no-defaults -u root -p%ROOT_PWD% --default-character-set=utf8mb4 < "%SQL%"
if errorlevel 1 (
  echo 导入失败，检查密码和 init.sql
  pause
  exit /b 1
)

rem 演示数据，答辩时统计看板不会是空的
if exist "%DEMO%" (
  echo 导入演示数据...
  "%MYSQL_BIN%\mysql.exe" --no-defaults -u root -p%ROOT_PWD% --default-character-set=utf8mb4 pet_health_system < "%DEMO%"
  if errorlevel 1 (
    echo [错误] 演示数据导入失败，请检查上面的 MySQL 输出。
    pause
    exit /b 1
  )
)

echo.
echo 完成。账号：admin/admin123  owner01/123456  doctor01/123456  owner02/123456
pause

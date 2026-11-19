@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set ROOT=%~dp0..\..
set APP=%ROOT%\pet_health_system
set MYSQL_BIN=%~dp0mysql\bin
set OLLAMA_EXE=%~dp0ollama\ollama.exe
set OLLAMA_MODELS=%~dp0ollama\models

rem ---- MySQL ----
if not exist "%MYSQL_BIN%\mysqld.exe" (
  echo [错误] 没找到 MySQL，请先运行 01-初始化数据库.bat
  pause
  exit /b 1
)

"%MYSQL_BIN%\mysqladmin.exe" --no-defaults -u root -p123456 ping >nul 2>&1
if errorlevel 1 (
  echo 启动 MySQL...
  start "pet-mysql" /min "%MYSQL_BIN%\mysqld.exe" --no-defaults --basedir="%~dp0mysql" --datadir="%~dp0mysql\data" --port=3306 --console
  timeout /t 5 >nul
)

rem ---- Ollama ----
if exist "%OLLAMA_EXE%" (
  tasklist /FI "IMAGENAME eq ollama.exe" | find /I "ollama.exe" >nul
  if errorlevel 1 (
    echo 启动 Ollama...
    start "pet-ollama" /min "%OLLAMA_EXE%" serve
    timeout /t 3 >nul
  )
) else (
  echo [提示] 没找到 ollama，AI 功能用不了，其他功能正常
)

rem ---- 后端 ----
set PY=python
if exist "%~dp0python\python.exe" set PY=%~dp0python\python.exe
if exist "%APP%\venv\Scripts\python.exe" set PY=%APP%\venv\Scripts\python.exe

cd /d "%APP%"
echo 启动后端，稍等几秒...
start "pet-app" "%PY%" -m uvicorn main:app --host 0.0.0.0 --port 8000
timeout /t 6 >nul

start "" http://127.0.0.1:8000
echo 浏览器打开后就是这个系统，关掉命令行窗口服务也不会停。
echo 要停服务请运行 03-停止系统.bat
pause

@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set ROOT=%~dp0..\..
set APP=%ROOT%\pet_health_system
set MYSQL_BIN=%~dp0mysql\bin
set OLLAMA_EXE=%~dp0ollama\ollama.exe
set OLLAMA_MODELS=%~dp0ollama\models

rem ---- 先确认后端解释器可用，迁移目录后的 venv 可能已经失效 ----
set PY=python
if exist "%APP%\venv\Scripts\python.exe" (
  "%APP%\venv\Scripts\python.exe" -c "import uvicorn" >nul 2>&1
  if not errorlevel 1 set "PY=%APP%\venv\Scripts\python.exe"
)
if exist "%ROOT%\.runtime\python\python.exe" (
  "%ROOT%\.runtime\python\python.exe" -c "import uvicorn" >nul 2>&1
  if not errorlevel 1 set "PY=%ROOT%\.runtime\python\python.exe"
)
if exist "%~dp0python\python.exe" (
  "%~dp0python\python.exe" -c "import uvicorn" >nul 2>&1
  if not errorlevel 1 set "PY=%~dp0python\python.exe"
)
"%PY%" -c "import uvicorn" >nul 2>&1
if errorlevel 1 (
  echo [错误] 找不到可用的 Python 和后端依赖，请查看打包说明。
  pause
  exit /b 1
)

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
cd /d "%APP%"
echo 启动后端，稍等几秒...
start "pet-app" "%PY%" -m uvicorn main:app --host 0.0.0.0 --port 8000
timeout /t 6 >nul

start "" http://127.0.0.1:8000
echo 浏览器打开后就是这个系统，关掉命令行窗口服务也不会停。
echo 要停服务请运行 03-停止系统.bat
pause

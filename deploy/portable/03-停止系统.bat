@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 停止后端...
taskkill /F /FI "WINDOWTITLE eq pet-app*" /T >nul 2>&1
for %%p in (python.exe pythonw.exe) do taskkill /F /FI "IMAGENAME eq %%p" /FI "WINDOWTITLE eq pet-app*" >nul 2>&1

echo 停止 Ollama...
taskkill /F /IM ollama.exe >nul 2>&1

echo 停止 MySQL...
"%~dp0mysql\bin\mysqladmin.exe" --no-defaults -u root -p123456 shutdown >nul 2>&1

echo 已停止，可以直接拔 U 盘。
pause

@echo off
echo OpenClaw Memory - 本地记忆系统安装
echo 当前以"可编辑安装"方式挂载到 Python 环境：
python -m pip install -e "%~dp0"
echo.
echo 安装完成。可运行：
echo   python -m openclaw_memory remember "测试记忆"
echo   python -m openclaw_memory recall "测试"
pause

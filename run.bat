@echo off

REM 确保脚本在当前目录运行
cd /d %~dp0

REM 创建虚拟环境（如果不存在）
if not exist "venv" (
    echo 创建Python虚拟环境...
    python -m venv venv
)

REM 激活虚拟环境
echo 激活虚拟环境...
call venv\Scripts\activate

REM 安装依赖
if exist "requirements.txt" (
    echo 安装依赖包...
    pip install -r requirements.txt
)

REM 启动量化交易系统
start cmd /k "echo 启动量化交易系统... & python main.py"

REM 等待3秒后启动监控面板
ping -n 3 127.0.0.1 > nul
start cmd /k "echo 启动交易监控面板... & streamlit run dashboard.py"

REM 保持命令窗口打开，按任意键退出
echo 量化交易系统和监控面板已启动
pause
#!/bin/bash
# Anty 启动脚本 🐜

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

echo "🐜 Anty - 你的智能远程编程助手"
echo "========================================"
echo ""

# 检查 .env
if [ ! -f ".env" ]; then
    echo "❌ 错误：未找到 .env 文件"
    echo ""
    echo "请配置："
    echo "1. cp .env.example .env"
    echo "2. 编辑 .env 填入 Token 和 Chat ID"
    echo ""
    exit 1
fi

# 检查 Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误：未找到 Python 3"
    exit 1
fi

# 创建虚拟环境
if [ ! -d "venv" ]; then
    echo "📦 创建虚拟环境..."
    python3 -m venv venv
fi

# 激活
source venv/bin/activate

# 安装依赖
echo "📥 安装依赖..."
pip install -q -r requirements.txt

# Anty 功能提示
echo ""
echo "🐜 Anty 功能清单："
echo "  🎤 语音识别 - 说话即执行（支持离线）"
echo "  📸 图片识别 - 拍照识别代码/UI/错误"
echo "  🧠 AI 意图理解 - 自然语言转命令"
echo "  🎯 Skills 系统 - 调用和安装 Skills"
echo "  🔒 安全保护 - 完整安全机制"
echo ""
echo "✅ 启动 Anty..."
echo ""

# 启动
python3 anty.py

#!/bin/bash
# Anty 自动启动卸载脚本

set -e

echo "🐜 Anty 自动启动卸载程序"
echo "================================"
echo ""

# LaunchAgents 目录
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.anty.assistant.plist"
PLIST_PATH="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

echo "🔍 检查服务..."
if [ ! -f "$PLIST_PATH" ]; then
    echo "⚠️  未找到 Anty 服务配置"
    echo "   路径: $PLIST_PATH"
    exit 1
fi

echo "✅ 找到服务配置"
echo ""

echo "🛑 停止服务..."
# 卸载服务
if launchctl list | grep -q "com.anty.assistant"; then
    launchctl unload "$PLIST_PATH"
    echo "✅ 服务已停止"
else
    echo "⚠️  服务未运行"
fi

echo ""
echo "🗑️  删除配置文件..."
rm -f "$PLIST_PATH"
echo "✅ 配置文件已删除"

echo ""
echo "🧹 清理日志..."
rm -f /tmp/anty.log
rm -f /tmp/anty.error.log
echo "✅ 日志已清理"

echo ""
echo "================================"
echo "✅ 卸载完成！"
echo ""
echo "💡 提示:"
echo "   • Anty 不会再自动启动"
echo "   • 可以手动运行: ./start_anty.sh"
echo "   • 如需重新安装: ./install_autostart.sh"
echo ""

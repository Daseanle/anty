#!/bin/bash
# Anty 自动启动安装脚本

set -e

echo "🐜 Anty 自动启动安装程序"
echo "================================"
echo ""

# 检查是否在正确的目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# LaunchAgents 目录
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.anty.assistant.plist"
PLIST_SOURCE="$SCRIPT_DIR/$PLIST_NAME"
PLIST_DEST="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

echo "📁 检查目录..."
# 创建 LaunchAgents 目录（如果不存在）
if [ ! -d "$LAUNCH_AGENTS_DIR" ]; then
    mkdir -p "$LAUNCH_AGENTS_DIR"
    echo "✅ 创建 LaunchAgents 目录"
fi

echo ""
echo "📋 安装配置文件..."
# 复制 plist 文件
if [ -f "$PLIST_SOURCE" ]; then
    cp "$PLIST_SOURCE" "$PLIST_DEST"
    echo "✅ 已复制配置文件到: $PLIST_DEST"
else
    echo "❌ 错误: 找不到 $PLIST_SOURCE"
    exit 1
fi

echo ""
echo "🔧 设置权限..."
# 设置正确的权限
chmod 644 "$PLIST_DEST"
echo "✅ 权限设置完成"

echo ""
echo "🚀 加载服务..."
# 卸载旧服务（如果存在）
if launchctl list | grep -q "com.anty.assistant"; then
    launchctl unload "$PLIST_DEST" 2>/dev/null || true
    echo "⚠️  已卸载旧服务"
fi

# 加载新服务
launchctl load "$PLIST_DEST"
echo "✅ 服务已加载"

echo ""
echo "✅ 检查服务状态..."
sleep 2
if launchctl list | grep -q "com.anty.assistant"; then
    echo "✅ Anty 服务运行中！"
else
    echo "⚠️  服务可能未正常启动，请检查日志"
fi

echo ""
echo "================================"
echo "🎉 安装完成！"
echo ""
echo "📝 服务信息:"
echo "   名称: com.anty.assistant"
echo "   配置: $PLIST_DEST"
echo "   日志: /tmp/anty.log"
echo "   错误: /tmp/anty.error.log"
echo ""
echo "🔧 管理命令:"
echo "   查看状态: launchctl list | grep anty"
echo "   停止服务: launchctl unload $PLIST_DEST"
echo "   启动服务: launchctl load $PLIST_DEST"
echo "   查看日志: tail -f /tmp/anty.log"
echo "   查看错误: tail -f /tmp/anty.error.log"
echo ""
echo "💡 提示:"
echo "   • Anty 将在系统启动时自动运行"
echo "   • 如果崩溃会自动重启"
echo "   • 可以随时通过 Telegram 使用"
echo ""
echo "🐜 Anty - Always Near To You!"

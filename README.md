# Antigravity Remote Bridge

> 通过 Telegram 手机远程控制 Mac 开发环境的智能桥接器

## 🎯 功能特性

- ✅ **远程命令执行**: 在手机上执行 Mac 终端命令
- ✅ **实时截屏**: 随时查看 Mac 屏幕状态
- ✅ **任务管理**: 添加待办任务，让 Antigravity 自动处理
- ✅ **iOS 构建触发**: 远程启动 Xcode 构建流程
- ✅ **系统监控**: 查看 CPU、内存、磁盘使用情况
- ✅ **安全认证**: 仅授权的 Chat ID 可以控制

## 🚀 快速开始

### 1. 获取 Telegram Bot Token

1. 在 Telegram 中搜索 `@BotFather`
2. 发送 `/newbot` 并按提示创建机器人
3. 复制获得的 Token（格式类似：`123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11`）

### 2. 获取你的 Chat ID

1. 在 Telegram 中搜索 `@userinfobot`
2. 发送任意消息
3. 复制返回的 `Id` 数字

### 3. 配置环境

```bash
cd /Volumes/MOVESPEED/下载/AIcode/remote_bridge

# 复制配置模板
cp .env.example .env

# 编辑配置文件
nano .env
```

在 `.env` 文件中填入：
```
TELEGRAM_BOT_TOKEN=你的_Bot_Token
ADMIN_CHAT_ID=你的_Chat_ID
WORKSPACE_PATH=/Volumes/MOVESPEED/下载/AIcode/iosapp
```

### 4. 启动 Bot

```bash
chmod +x start_bot.sh
./start_bot.sh
```

### 5. 在手机上测试

1. 在 Telegram 中找到你创建的 Bot
2. 发送 `/start` 开始使用
3. 发送 `/help` 查看所有命令

## 📱 可用命令

| 命令 | 说明 | 示例 |
|------|------|------|
| `/start` | 启动 Bot | - |
| `/help` | 查看帮助 | - |
| `/status` | 系统状态 | - |
| `/screenshot` | 截取屏幕 | - |
| `/exec <命令>` | 执行命令 | `/exec ls -la` |
| `/task <描述>` | 添加任务 | `/task 修复构建错误` |
| `/build` | 触发构建 | - |
| `/logs` | 查看日志 | - |

## 🔒 安全特性

1. **Chat ID 白名单**: 只有配置的 Chat ID 可以控制
2. **危险命令拦截**: 自动拦截 `rm -rf /` 等危险操作
3. **命令超时保护**: 防止长时间运行的命令阻塞
4. **输出长度限制**: 防止超长输出导致 Telegram API 错误

## 💡 使用场景

### 场景 1: 外出时修复构建错误

```
你: /build
Bot: 🔨 正在触发构建脚本...
Bot: ❌ 构建失败: Missing signing certificate

你: /task 检查并修复签名证书配置
Bot: ✅ 任务已添加到待办清单！
```

### 场景 2: 远程查看项目状态

```
你: /exec git status
Bot: On branch main
     Your branch is up to date with 'origin/main'.

你: /screenshot
Bot: [发送当前 Mac 屏幕截图]
```

### 场景 3: 监控系统资源

```
你: /status
Bot: 📊 系统状态报告
     🖥 CPU: 45%
     💾 内存: 62% (10GB / 16GB)
     💿 磁盘: 78% (350GB / 500GB)
```

## 🛠 高级配置

### 后台运行（使用 launchd）

创建 `~/Library/LaunchAgents/com.antigravity.bridge.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.antigravity.bridge</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/bash</string>
        <string>/Volumes/MOVESPEED/下载/AIcode/remote_bridge/start_bot.sh</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
</dict>
</plist>
```

加载服务：
```bash
launchctl load ~/Library/LaunchAgents/com.antigravity.bridge.plist
```

## 🐛 故障排查

### Bot 无响应

1. 检查 Mac 是否在运行 `bot_bridge.py`
2. 确认 `.env` 文件配置正确
3. 验证 Chat ID 是否匹配

### 命令执行失败

1. 检查工作区路径是否正确
2. 确认命令在终端中可以正常运行
3. 查看 Bot 终端输出的错误信息

### 截图功能不工作

macOS 可能需要授予屏幕录制权限：
`系统偏好设置 > 安全性与隐私 > 屏幕录制`

## 📝 开发计划

- [ ] 支持微信 Bot 接口
- [ ] 添加语音指令识别
- [ ] 集成 Xcode 日志实时推送
- [ ] 支持多用户协作模式

## 📄 License

MIT License - 自由使用，欢迎改进！

---

**提交规范**: `feat: implement telegram remote bridge for mobile coding`

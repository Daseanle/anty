# 🐜 Anty - 你的智能远程编程助手

> 基于 OpenClaw 架构，集成 AI 语音视觉识别和完整安全保护

## 🎯 什么是 Anty？

**Anty** 是一个强大的手机远程编程助手，让你可以通过 Telegram：
- 🎤 **语音控制** - 说话即可执行命令（支持离线）
- 📸 **拍照识别** - 识别代码、错误、UI 设计
- 🧠 **智能理解** - 自然语言转命令
- 🎯 **Skills 生态** - 调用你的所有 Skills
- 🔒 **安全可靠** - 完整安全保护机制

---

## 🚀 快速开始

### 1. 配置环境

```bash
cd /Volumes/MOVESPEED/下载/AIcode/remote_bridge

# 复制配置模板
cp .env.example .env

# 编辑配置
nano .env
```

填入：
```
TELEGRAM_BOT_TOKEN=你的_Bot_Token
ADMIN_CHAT_ID=你的_Chat_ID
OPENAI_API_KEY=你的_OpenAI_Key  # 可选
```

### 2. 安装本地语音识别（推荐）

```bash
# 安装 Whisper（离线语音识别）
pip install -U openai-whisper

# 安装 ffmpeg
brew install ffmpeg
```

### 3. 启动 Anty

```bash
./start_anty.sh
```

### 4. 在手机上使用

打开 Telegram，找到你的 Bot：
```
/start  # 启动 Anty
```

---

## 🎤 语音控制

直接发送语音消息：

```
🎤 "查看 git 状态"
→ 执行 git status

🎤 "列出所有 Skills"
→ 显示已安装的 Skills

🎤 "构建 iOS 项目"
→ 执行构建脚本

🎤 "搜索微信相关的 Skills"
→ 搜索并显示结果
```

**特性**：
- ✅ 支持离线识别（使用本地 Whisper）
- ✅ 自动理解意图
- ✅ 智能转换为命令
- ✅ 中文识别准确率高

---

## 📸 图片识别

拍照发送：

```
📸 [Xcode 错误截图]
→ Anty 识别错误类型并提供建议

📸 [UI 设计图]
→ Anty 识别为设计图，建议生成代码

📸 [代码截图]
→ Anty 识别为代码，建议使用 OCR
```

---

## 🎯 Skills 系统

### 查看 Skills

```
/skills
```

显示所有已安装的 Skills（你已有 18 个）：
- AI-Short-Video-Factory
- wechat-article-publisher
- xhs-note-creator
- local-whisper-skill ⭐ 新增
- ... 等 18 个

### 搜索 Skills

```
/search 微信
```

### 查看详情

```
/skill local-whisper-skill
```

### 执行 Skill

```
/run local-whisper-skill audio.mp3
```

### 安装新 Skill

```
/install https://github.com/user/awesome-skill
```

---

## 💬 自然语言

直接发送文字消息：

```
💬 "查看文件列表"
→ 执行 ls -la

💬 "提交代码"
→ 执行 git add . && git commit

💬 "搜索 TODO"
→ 执行 grep -r "TODO" .
```

---

## 🔒 安全特性

✅ **严格工作区隔离** - 只在 AIcode 目录操作
✅ **敏感文件保护** - 自动拦截 .env, .key 等
✅ **密钥自动脱敏** - 输出中的密钥自动隐藏
✅ **命令白名单** - 只允许安全命令
✅ **完整审计日志** - 所有操作可追溯

---

## 📊 完整功能对比

| 功能 | Anty | OpenClaw |
|------|------|----------|
| 语音识别 | ✅ 离线 + 在线 | ✅ 在线 |
| 图片识别 | ✅ | ❌ |
| Skills 系统 | ✅ | ✅ |
| 自然语言 | ✅ | ✅ |
| 安全保护 | ✅ 增强 | ✅ |
| Telegram | ✅ | ✅ |
| WhatsApp | ❌ | ✅ |
| WebSocket | ❌ 规划中 | ✅ |

---

## 🎬 完整使用演示

### 场景 1: 语音 + Skills

```
你: 🎤 "用小红书技能生成健康饮食笔记"

Anty: 📝 识别: 用小红书技能生成健康饮食笔记
Anty: 🤖 执行 Skill: xhs-note-creator
Anty: ✅ 
标题: 🥗 健康饮食的7个黄金法则
封面已生成
正文卡片已生成
```

### 场景 2: 拍照 + 识别

```
你: 📸 [Xcode 错误截图]

Anty: 📊 图片分析
类型: error_screenshot
描述: 检测到错误信息
建议: 请描述错误，Anty 可以帮你调试
```

### 场景 3: 自然语言 + 执行

```
你: 💬 "查看 git 状态"

Anty: 🤖 理解为: git status
Anty: ✅ 
On branch main
Your branch is up to date
```

---

## 🛠 本地 Whisper Skill

Anty 已集成本地语音识别 Skill！

**优势**：
- ✅ 完全离线，不需要网络
- ✅ 不需要 OpenAI API Key
- ✅ 隐私保护，数据不上传
- ✅ 快速响应

**使用**：
```bash
# 直接发语音消息即可
# Anty 会自动使用本地 Whisper

# 或手动执行
/run local-whisper-skill audio.mp3
```

**模型**：
- 默认使用 `base` 模型（74 MB）
- 平衡速度和准确率
- 支持中文、英文等 99 种语言

---

## 📝 配置文件

Anty 的配置存储在 `~/.anty/` 目录：

```
~/.anty/
├── audit.log          # 审计日志
└── (未来扩展)
```

---

## 🔮 未来计划

基于 OpenClaw 的启发，Anty 将继续进化：

- [ ] WebSocket 控制平面（实时通信）
- [ ] 多渠道支持（WhatsApp, Slack 等）
- [ ] Canvas 可视化工作区
- [ ] Agent-to-Agent 通信
- [ ] Docker 沙箱执行
- [ ] Tailscale 远程访问
- [ ] 连续对话（上下文记忆）
- [ ] 代码自动修复

---

## 📚 相关文档

- `README_ULTIMATE.md` - 终极版完整文档
- `README_AI.md` - AI 功能文档
- `README_SECURITY.md` - 安全机制文档
- `OPENCLAW_ANALYSIS.md` - OpenClaw 深度分析

---

## 🐜 为什么叫 Anty？

**Ant** = 蚂蚁 🐜
- 小巧但强大
- 勤劳且高效
- 团队协作（Skills 生态）
- 永不停歇（24/7 待命）

**Anty** = 你的 AI 助手
- **An**swer **T**o **Y**ou
- **A**I **N**atural **T**alk **Y**ield
- Always Near To You

---

## 🎊 总结

🐜 **Anty** 是你的智能远程编程助手：

1. 🎤 **说话即可** - 离线语音识别
2. 📸 **拍照即懂** - AI 识别代码/UI/错误
3. 🧠 **智能理解** - 自然语言转命令
4. 🎯 **Skills 生态** - 18 个 Skills 随时调用
5. 🔒 **安全可靠** - 完整安全保护

**立即开始**：
```bash
./start_anty.sh
```

---

**提交规范**: `feat: introduce Anty - AI-powered remote coding assistant with local Whisper`

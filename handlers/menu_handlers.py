#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 菜单处理模块
处理所有菜单按钮的点击事件
"""

def handle_menu_buttons(bot, message, skills_manager, executor, safe_send_message, security):
    """处理菜单按钮点击"""
    from telebot import types
    from .system_handlers import get_status, send_screen
    
    if message.text == "🎯 Skills":
        markup = create_skills_menu()
        bot.send_message(message.chat.id, "🎯 *Skills 管理*\n\n选择操作：", 
                        parse_mode='Markdown', reply_markup=markup)
    
    elif message.text == "🏪 商店":
        # Skills Hub 商店
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_search = types.InlineKeyboardButton("🔍 搜索 Skills", callback_data="hub_search")
        btn_categories = types.InlineKeyboardButton("📋 浏览分类", callback_data="hub_categories")
        btn_trending = types.InlineKeyboardButton("🔥 热门 Skills", callback_data="hub_trending")
        btn_recommend = types.InlineKeyboardButton("💡 推荐 Skills", callback_data="hub_recommend")
        
        markup.add(btn_search, btn_categories)
        markup.add(btn_trending, btn_recommend)
        
        bot.send_message(message.chat.id, 
                        "🏪 *Skills 商店*\n\n浏览和安装 Skills：",
                        parse_mode='Markdown', reply_markup=markup)
    
    elif message.text == "📊 状态":
        get_status(bot, message, skills_manager, security)
    
    elif message.text == "📦 Git":
        # Git 操作菜单
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_status = types.InlineKeyboardButton("📊 状态", callback_data="git_status")
        btn_log = types.InlineKeyboardButton("📜 日志", callback_data="git_log")
        btn_diff = types.InlineKeyboardButton("🔍 差异", callback_data="git_diff")
        btn_commit = types.InlineKeyboardButton("💾 提交", callback_data="git_commit")
        btn_push = types.InlineKeyboardButton("⬆️ 推送", callback_data="git_push")
        btn_pull = types.InlineKeyboardButton("⬇️ 拉取", callback_data="git_pull")
        
        markup.add(btn_status, btn_log)
        markup.add(btn_diff, btn_commit)
        markup.add(btn_push, btn_pull)
        
        bot.send_message(message.chat.id, "📦 *Git 操作*\n\n选择操作：",
                        parse_mode='Markdown', reply_markup=markup)
    
    elif message.text == "🔨 构建":
        bot.send_message(message.chat.id, "🔨 开始构建...")
        result = executor.execute("bash iosapp/auto_build.sh", timeout=300)
        if result['success']:
            bot.send_message(message.chat.id, "✅ 构建完成")
        else:
            bot.send_message(message.chat.id, f"❌ 构建失败: {result['error']}")
    
    elif message.text == "🧪 测试":
        bot.send_message(message.chat.id, "🧪 运行测试...")
        result = executor.execute("npm test", timeout=120)
        if result['success']:
            output = result['output'] or "✅ 测试通过"
            safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, f"❌ 测试失败: {result['error']}")
    
    elif message.text == "📸 截图":
        send_screen(bot, message, security)
    
    elif message.text == "📝 日志":
        # 日志查看菜单
        markup = types.InlineKeyboardMarkup(row_width=2)
        btn_audit = types.InlineKeyboardButton("🔍 审计日志", callback_data="logs_audit")
        btn_error = types.InlineKeyboardButton("❌ 错误日志", callback_data="logs_error")
        btn_recent = types.InlineKeyboardButton("📋 最近操作", callback_data="logs_recent")
        
        markup.add(btn_audit, btn_error)
        markup.add(btn_recent)
        
        bot.send_message(message.chat.id, "📝 *日志查看*\n\n选择日志类型：",
                        parse_mode='Markdown', reply_markup=markup)
    
    elif message.text == "🆘 帮助":
        send_help(bot, message)

def create_skills_menu():
    """创建 Skills 菜单键盘"""
    from telebot import types
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    # Skills 操作按钮
    btn_list = types.InlineKeyboardButton("📋 列出所有", callback_data="skills_list")
    btn_search = types.InlineKeyboardButton("🔍 搜索", callback_data="skills_search")
    btn_install = types.InlineKeyboardButton("📥 安装", callback_data="skills_install")
    btn_back = types.InlineKeyboardButton("◀️ 返回主菜单", callback_data="main_menu")
    
    markup.add(btn_list, btn_search)
    markup.add(btn_install)
    markup.add(btn_back)
    
    return markup

def send_help(bot, message):
    """发送帮助信息"""
    help_text = """
🆘 *Anty 使用指南*

🎤 *语音控制*
发送语音消息，例如：
• "查看 git 状态"
• "列出所有 Skills"

📸 *图片识别*
拍照发送代码/错误/UI 设计图

🎯 *Skills 系统*
/skills - 列出所有 Skills
/run <skill> - 执行 Skill

⚙️ *命令执行*
/exec <cmd> - 执行命令
/status - 系统状态
/screenshot - 截屏

💬 *自然语言*
直接发消息即可！
    """
    
    bot.send_message(message.chat.id, help_text, parse_mode='Markdown')

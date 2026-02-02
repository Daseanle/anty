#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 文本处理模块
处理 Telegram 文本消息的意图理解和执行
"""

def handle_text(bot, message, intent_engine, executor, skills_manager, safe_send_message):
    """处理普通文本消息（非菜单按钮）"""
    text = message.text.strip()
    intent_type, command, confidence = intent_engine.understand(text)
    
    # 处理特殊命令
    if command == 'list_skills':
        skills = skills_manager.list_skills()
        skills_text = f"🎯 *已加载的 Skills* ({len(skills)} 个):\n\n"
        for skill in skills[:10]:
            skills_text += f"• `{skill}`\n"
        bot.send_message(message.chat.id, skills_text, parse_mode='Markdown')
        return
    elif command == 'system_status':
        from .system_handlers import get_status
        get_status(bot, message, skills_manager)
        return
    elif command == 'screenshot':
        from .system_handlers import send_screen
        send_screen(bot, message)
        return
    
    if intent_type == 'command' and confidence > 0.7:
        bot.send_message(message.chat.id, f"🤖 理解为: `{command}`", parse_mode='Markdown')
        result = executor.execute(command)
        
        if result['success']:
            output = result['output'] or "✅ 完成"
            safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
        else:
            bot.send_message(message.chat.id, f"❌ {result['error']}")
    else:
        bot.send_message(message.chat.id, f"✅ 收到: {command}")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - Skills 命令处理模块
处理 Skills 相关的所有命令
"""

def list_all_skills(bot, message, skills_manager, safe_send_message):
    """列出所有 Skills"""
    skills = skills_manager.list_skills()
    
    if not skills:
        bot.send_message(message.chat.id, "📭 未找到任何 Skills")
        return
    
    skills_text = f"🎯 *已加载的 Skills* ({len(skills)} 个):\n\n"
    for skill in skills:
        info = skills_manager.get_skill_info(skill)
        desc = info['description'][:80] + "..." if len(info['description']) > 80 else info['description']
        skills_text += f"• `{skill}`\n  {desc}\n\n"
    
    safe_send_message(message.chat.id, skills_text, parse_mode='Markdown')

def run_skill_command(bot, message, skills_manager, safe_send_message, security=None):
    """运行 Skill"""
    parts = message.text.replace('/run ', '', 1).strip().split(maxsplit=1)
    skill_name = parts[0] if parts else ""
    args = parts[1] if len(parts) > 1 else ""
    
    if not skill_name:
        bot.send_message(message.chat.id, "请提供 Skill 名称\n例: /run skill-name args")
        return
    
    bot.send_message(message.chat.id, f"⚙️ 执行 Skill: {skill_name}...")
    
    result = skills_manager.execute_skill(skill_name, args)
    
    if result['success']:
        output = result['output'] or "✅ 执行成功"
        safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, f"❌ {result['error']}")

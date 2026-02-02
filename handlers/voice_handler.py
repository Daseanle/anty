#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 语音处理模块
处理 Telegram 语音消息的识别和执行
"""

import os
from typing import Dict

def handle_voice(bot, message, voice_engine, intent_engine, executor, skills_manager, security, safe_send_message):
    """处理语音消息"""
    bot.send_message(message.chat.id, "🎤 正在识别语音...")
    
    try:
        file_info = bot.get_file(message.voice.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        voice_path = f"/tmp/voice_{message.message_id}.ogg"
        with open(voice_path, 'wb') as f:
            f.write(downloaded_file)
        
        text = voice_engine.transcribe_audio(voice_path)
        os.remove(voice_path)
        
        if "失败" in text or "错误" in text:
            bot.send_message(message.chat.id, f"❌ {text}")
            return
        
        bot.send_message(message.chat.id, f"📝 识别: {text}")
        
        # 理解意图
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
        
        if intent_type == 'command':
            bot.send_message(message.chat.id, f"🤖 执行: `{command}`", parse_mode='Markdown')
            result = executor.execute(command)
            
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(message.chat.id, f"❌ {result['error']}")
        else:
            bot.send_message(message.chat.id, f"✅ 收到: {command}")
        
        security.audit_log('VOICE', text, 'SUCCESS')
    
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ 语音处理失败: {str(e)}")
        security.audit_log('VOICE', str(e), 'ERROR')

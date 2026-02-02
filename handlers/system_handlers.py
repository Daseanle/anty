#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 系统命令处理模块
处理系统状态、截图等命令
"""

import time
import os
import psutil
from PIL import ImageGrab

def get_status(bot, message, skills_manager, security=None):
    """获取系统状态"""
    try:
        cpu = psutil.cpu_percent(interval=1)
        mem = psutil.virtual_memory()
        skills_count = len(skills_manager.list_skills())
        has_whisper = 'local-whisper-skill' in skills_manager.list_skills()
        
        status_text = f"""
📊 *系统状态*

🖥 CPU: {cpu}%
💾 内存: {mem.percent}% ({mem.used // (1024**3)}GB / {mem.total // (1024**3)}GB)

🎯 *Skills*: {skills_count} 个已加载
🎤 *语音识别*: {'✅ 本地 Whisper' if has_whisper else '⚠️ 需安装'}
📸 *图片识别*: ✅
🧠 *意图理解*: ✅

⏰ {time.strftime('%Y-%m-%d %H:%M:%S')}
        """
        
        bot.send_message(message.chat.id, status_text, parse_mode='Markdown')
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ {str(e)}")

def send_screen(bot, message, security=None):
    """发送截图"""
    bot.send_message(message.chat.id, "📸 截图中...")
    
    try:
        screenshot = ImageGrab.grab()
        path = "/tmp/screenshot.png"
        screenshot.save(path)
        
        with open(path, 'rb') as photo:
            bot.send_photo(message.chat.id, photo, caption=f"⏰ {time.strftime('%H:%M:%S')}")
        
        os.remove(path)
        if security:
            security.audit_log('SCREENSHOT', 'Desktop', 'SUCCESS')
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ {str(e)}")

def execute_cmd(bot, message, executor, safe_send_message):
    """执行命令"""
    cmd = message.text.replace('/exec ', '', 1).strip()
    if not cmd:
        bot.send_message(message.chat.id, "❌ 请提供命令")
        return
    
    bot.send_message(message.chat.id, f"⚙️ 执行: `{cmd}`", parse_mode='Markdown')
    result = executor.execute(cmd)
    
    if result['success']:
        output = result['output'] or "✅ 完成"
        safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, f"❌ {result['error']}")

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 图片处理模块
处理 Telegram 图片消息的识别和分析
"""

import os

def handle_photo(bot, message, vision_engine, security):
    """处理图片消息"""
    bot.send_message(message.chat.id, "📸 正在分析图片...")
    
    try:
        file_info = bot.get_file(message.photo[-1].file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        photo_path = f"/tmp/photo_{message.message_id}.jpg"
        with open(photo_path, 'wb') as f:
            f.write(downloaded_file)
        
        analysis = vision_engine.analyze_image(photo_path)
        
        response = f"""
📊 *图片分析*

类型: {analysis['type']}
描述: {analysis['description']}
建议: {analysis['suggested_action']}
        """
        
        bot.send_message(message.chat.id, response, parse_mode='Markdown')
        os.remove(photo_path)
        
        security.audit_log('PHOTO', analysis['type'], 'SUCCESS')
    
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ 图片处理失败: {str(e)}")
        security.audit_log('PHOTO', str(e), 'ERROR')

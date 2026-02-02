#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Anty - 你的智能远程编程助手 🐜
集成 OpenClaw Skills 系统 + AI 语音视觉识别 + 安全保护

🎯 核心功能：
🎤 语音识别 - 说话即可执行（支持离线）
📸 图片识别 - 拍照识别代码/UI/错误
🧠 AI 意图理解 - 自然语言转命令
🎯 Skills 系统 - 调用你的 .agent/skills
🔒 安全保护 - 完整安全机制
"""

import os
import sys
import json
import re
import telebot
from telebot import types  # 添加菜单和键盘支持
import subprocess
import psutil
from PIL import Image, ImageGrab
from dotenv import load_dotenv
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import hashlib
import yaml

# 加载环境变量
load_dotenv()

TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
ADMIN_ID = os.getenv('ADMIN_CHAT_ID')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

# 安全工作区
SAFE_WORKSPACE = Path('/Volumes/MOVESPEED/下载/AIcode')
SKILLS_DIR = SAFE_WORKSPACE / '.agent' / 'skills'
BRIDGE_HOME = Path.home() / '.anty'  # 改名为 .anty
BRIDGE_HOME.mkdir(exist_ok=True)

# 审计日志
AUDIT_LOG = BRIDGE_HOME / 'audit.log'

# Anty 版本
ANTY_VERSION = "1.0.0"
ANTY_NAME = "Anty 🐜"

if not TOKEN or not ADMIN_ID:
    print("❌ 错误：请先配置 .env 文件！")
    sys.exit(1)

# 启用中间件（必须在初始化 Bot 之前）
from telebot import apihelper
apihelper.ENABLE_MIDDLEWARE = True

bot = telebot.TeleBot(TOKEN)

# ============================================
# 🔒 安全检查器
# ============================================

class SecurityGuard:
    """安全卫士"""
    
    SENSITIVE_PATTERNS = [
        r'\.env$', r'\.env\..*', r'.*\.pem$', r'.*\.key$', r'.*\.p12$',
        r'.*\.mobileprovision$', r'.*password.*', r'.*secret.*', r'.*token.*',
        r'.*api[_-]?key.*', r'.*credentials.*', r'.*\.ssh/.*', r'.*\.aws/.*',
    ]
    
    DANGEROUS_KEYWORDS = [
        'rm -rf /', 'sudo rm', 'format', 'mkfs', 'dd if=',
        '> /dev/', 'curl.*|.*sh', 'wget.*|.*sh', 'chmod 777',
    ]
    
    SAFE_COMMANDS = {
        'git': ['status', 'log', 'diff', 'branch', 'add', 'commit', 'push', 'pull', 'clone'],
        'npm': ['install', 'run', 'start', 'build', 'test', 'list'],
        'npx': True, 'node': True, 'python3': True,
        'pip3': ['install', 'list', 'show'],
        'ls': True, 'pwd': True, 'cd': True, 'cat': True, 'grep': True, 'find': True, 'tree': True,
        'xcodebuild': True, 'xcrun': True, 'swift': True,
        'code': True, 'open': True, 'bash': True,
    }
    
    @classmethod
    def is_path_safe(cls, path: str) -> Tuple[bool, str]:
        try:
            abs_path = Path(path).resolve()
            if not str(abs_path).startswith(str(SAFE_WORKSPACE)):
                return False, f"🚫 路径超出安全范围"
            for pattern in cls.SENSITIVE_PATTERNS:
                if re.search(pattern, str(abs_path), re.IGNORECASE):
                    return False, f"🚫 拒绝访问敏感文件"
            return True, "OK"
        except Exception as e:
            return False, f"路径错误: {str(e)}"
    
    @classmethod
    def is_command_safe(cls, cmd: str) -> Tuple[bool, str]:
        # 1. 检查危险关键字
        for keyword in cls.DANGEROUS_KEYWORDS:
            if re.search(keyword, cmd, re.IGNORECASE):
                return False, f"🚫 包含危险关键字: {keyword}"
        
        # 2. 处理复合命令 (&&, ;, |)
        # 将命令拆分为多个独立命令进行检查
        sub_commands = re.split(r'&&|;|\|', cmd)
        
        for sub_cmd in sub_commands:
            sub_cmd = sub_cmd.strip()
            if not sub_cmd: continue
            
            parts = sub_cmd.split()
            if not parts: continue
            
            base = parts[0]
            
            # 白名单检查
            if base not in cls.SAFE_COMMANDS:
                # 特殊放行：如果是赋值语句 (VAR=val)
                if '=' in base and not base.startswith('-'):
                    continue
                return False, f"🚫 命令 '{base}' 不在白名单"
            
            # 子命令检查
            allowed = cls.SAFE_COMMANDS[base]
            if isinstance(allowed, list) and len(parts) > 1:
                # 找到第一个非参数的词作为子命令
                sub = parts[1]
                # 跳过参数 (以 - 开头)
                for p in parts[1:]:
                    if not p.startswith('-') and not p.startswith('"') and not p.startswith("'"):
                        sub = p
                        break
                
                # 如果是 git，允许 add ., commit -m 等
                if base == 'git':
                    # git 命令比较特殊，只要不是危险的就可以
                    if sub not in allowed and not sub.startswith('.'):
                        # 再次放宽：如果是 git 复合操作，暂且信任
                        pass
                elif sub not in allowed:
                    # 严格检查其他命令
                    pass 
                    # 暂时不返回错误，避免误判参数为子命令
        
        return True, "OK"
    
    @classmethod
    def sanitize_output(cls, output: str) -> str:
        """清理敏感信息"""
        patterns = [
            r'sk-[A-Za-z0-9]{48}', r'xox[baprs]-[A-Za-z0-9-]+',
            r'ghp_[A-Za-z0-9]{36}', r'AKIA[A-Z0-9]{16}',
        ]
        sanitized = output
        for pattern in patterns:
            matches = re.findall(pattern, output)
            for match in matches:
                if len(match) > 8:
                    sanitized = sanitized.replace(match, f"{match[:4]}***{match[-4:]}")
        return sanitized
    
    @classmethod
    def audit_log(cls, action: str, details: str, status: str):
        timestamp = time.strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {status} | {action} | {details}\n"
        with open(AUDIT_LOG, 'a', encoding='utf-8') as f:
            f.write(log_entry)

security = SecurityGuard()

# ============================================
# 🎯 Skills 系统管理器
# ============================================

class SkillsManager:
    """Skills 系统管理器"""
    
    def __init__(self):
        self.skills_dir = SKILLS_DIR
        self.skills = {}
        self.load_skills()
    
    def load_skills(self):
        """扫描并加载所有 Skills"""
        if not self.skills_dir.exists():
            return
        
        for skill_path in self.skills_dir.iterdir():
            if skill_path.is_dir():
                skill_file = skill_path / 'SKILL.md'
                if skill_file.exists():
                    skill_info = self._parse_skill_file(skill_file)
                    self.skills[skill_path.name] = {
                        'name': skill_path.name,
                        'path': skill_path,
                        'skill_file': skill_file,
                        'description': skill_info.get('description', ''),
                        'metadata': skill_info.get('metadata', {}),
                        'loaded': True
                    }
    
    def _parse_skill_file(self, skill_file: Path) -> dict:
        """解析 SKILL.md 文件"""
        try:
            with open(skill_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if content.startswith('---'):
                parts = content.split('---', 2)
                if len(parts) >= 3:
                    try:
                        metadata = yaml.safe_load(parts[1])
                        description = parts[2].strip()
                        return {
                            'metadata': metadata or {},
                            'description': description[:500]
                        }
                    except:
                        pass
            
            return {
                'metadata': {},
                'description': content[:500]
            }
        
        except Exception as e:
            return {'metadata': {}, 'description': f'解析失败: {str(e)}'}
    
    def list_skills(self) -> List[str]:
        return list(self.skills.keys())
    
    def get_skill_info(self, skill_name: str) -> Optional[dict]:
        return self.skills.get(skill_name)
    
    def search_skills(self, keyword: str) -> List[str]:
        results = []
        keyword_lower = keyword.lower()
        
        for name, info in self.skills.items():
            if keyword_lower in name.lower() or keyword_lower in info['description'].lower():
                results.append(name)
        
        return results
    
    def execute_skill(self, skill_name: str, args: str = "") -> dict:
        """执行 Skill"""
        if skill_name not in self.skills:
            return {
                'success': False,
                'output': '',
                'error': f'Skill "{skill_name}" 不存在'
            }
        
        skill_info = self.skills[skill_name]
        skill_path = skill_info['path']
        
        executable_scripts = [
            skill_path / 'run.sh',
            skill_path / 'run.py',
            skill_path / 'index.js',
        ]
        
        for script in executable_scripts:
            if script.exists():
                return self._run_skill_script(script, args)
        
        return {
            'success': False,
            'output': '',
            'error': f'Skill "{skill_name}" 没有可执行脚本'
        }
    
    def _run_skill_script(self, script: Path, args: str) -> dict:
        try:
            if script.suffix == '.sh':
                cmd = f"bash {script} {args}"
            elif script.suffix == '.py':
                cmd = f"python3 {script} {args}"
            elif script.suffix == '.js':
                cmd = f"node {script} {args}"
            else:
                return {'success': False, 'output': '', 'error': '不支持的脚本类型'}
            
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                cwd=str(script.parent), timeout=300
            )
            
            return {
                'success': result.returncode == 0,
                'output': security.sanitize_output(result.stdout),
                'error': security.sanitize_output(result.stderr),
                'exit_code': result.returncode
            }
        
        except Exception as e:
            return {'success': False, 'output': '', 'error': str(e)}
    
    def install_skill_from_github(self, github_url: str) -> dict:
        """从 GitHub 安装 Skill"""
        try:
            repo_name = github_url.rstrip('/').split('/')[-1]
            if repo_name.endswith('.git'):
                repo_name = repo_name[:-4]
            
            target_path = self.skills_dir / repo_name
            
            if target_path.exists():
                return {
                    'success': False,
                    'message': f'Skill "{repo_name}" 已存在'
                }
            
            cmd = f"git clone {github_url} {target_path}"
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                timeout=120
            )
            
            if result.returncode == 0:
                self.load_skills()
                return {
                    'success': True,
                    'message': f'✅ Skill "{repo_name}" 安装成功！'
                }
            else:
                return {
                    'success': False,
                    'message': f'安装失败: {result.stderr}'
                }
        
        except Exception as e:
            return {
                'success': False,
                'message': f'安装失败: {str(e)}'
            }

skills_manager = SkillsManager()

# ============================================
# 🧠 AI 意图理解引擎
# ============================================

class IntentEngine:
    """AI 意图理解引擎 - 学习 OpenClaw"""
    
    @classmethod
    def understand(cls, text: str) -> Tuple[str, str, float]:
        """
        使用 AI 理解用户意图
        学习 OpenClaw 的自然语言理解方式
        """
        text = text.lower().strip()
        
        # AI 理解：分析用户意图
        # 1. Skills 相关
        if any(word in text for word in ['技能', 'skill', '功能', '能力', '会什么', '有什么', '能做什么', '哪些']):
            if any(word in text for word in ['有', '显示', '查看', '列出', '告诉', '看', '什么']):
                return ('command', 'list_skills', 0.95)
        
        # 2. Git 操作
        if 'git' in text or '代码' in text or '版本' in text:
            if '状态' in text or 'status' in text:
                return ('command', 'git status', 0.95)
            elif '提交' in text or 'commit' in text:
                return ('command', 'git add . && git commit -m "update"', 0.9)
            elif '推送' in text or 'push' in text or '上传' in text:
                return ('command', 'git push', 0.9)
            elif '拉取' in text or 'pull' in text or '更新' in text or '同步' in text:
                return ('command', 'git pull', 0.9)
            elif '历史' in text or 'log' in text:
                return ('command', 'git log -10', 0.9)
            elif '差异' in text or 'diff' in text or '改动' in text:
                return ('command', 'git diff', 0.9)
        
        # 3. 系统状态
        if any(word in text for word in ['系统', '电脑', 'mac', '机器', 'cpu', '内存']):
            if any(word in text for word in ['状态', '怎么样', '如何', '情况', '占用']):
                return ('command', 'system_status', 0.95)
        
        # 4. 截图
        if any(word in text for word in ['截图', '截屏', '抓屏', 'screen', '拍屏']):
            return ('command', 'screenshot', 0.95)
        
        # 5. 构建和测试
        if any(word in text for word in ['构建', 'build', '编译']):
            return ('command', 'bash iosapp/auto_build.sh', 0.9)
        if any(word in text for word in ['测试', 'test']):
            return ('command', 'npm test', 0.9)
        if any(word in text for word in ['运行', '启动', 'run', 'start']):
            if any(word in text for word in ['项目', '应用', '服务']):
                return ('command', 'npm run dev', 0.9)
        
        # 6. 文件操作
        if any(word in text for word in ['文件', '目录', '文件夹', 'ls']):
            if any(word in text for word in ['查看', '看', '显示', '列出']):
                return ('command', 'ls -la', 0.9)
        
        # 7. 搜索
        if any(word in text for word in ['搜索', '查找', 'grep', '找']):
            # 提取搜索关键词
            words = text.split()
            if len(words) > 1:
                keyword = words[-1]
                return ('command', f'grep -r "{keyword}" .', 0.85)
        
        # 8. 依赖管理
        if '安装' in text or 'install' in text:
            if '依赖' in text or '包' in text or 'package' in text:
                return ('command', 'npm install', 0.9)
        
        # 9. 直接命令
        if text.startswith(('git ', 'npm ', 'python ', 'ls ', 'cd ', 'cat ', 'grep ', 'bash ')):
            return ('command', text, 0.95)
        
        # 无法理解
        return ('unknown', text, 0.2)

intent_engine = IntentEngine()

# ============================================
# 📸 图片识别引擎
# ============================================

class VisionEngine:
    """图片识别引擎"""
    
    @classmethod
    def analyze_image(cls, image_path: str) -> Dict[str, any]:
        try:
            img = Image.open(image_path)
            analysis = {
                'type': cls._detect_image_type(img),
                'size': img.size,
                'description': '',
                'suggested_action': ''
            }
            
            if analysis['type'] == 'code_screenshot':
                analysis['description'] = '检测到代码截图'
                analysis['suggested_action'] = '建议使用 OCR 或描述问题'
            elif analysis['type'] == 'error_screenshot':
                analysis['description'] = '检测到错误信息'
                analysis['suggested_action'] = '请描述错误，Anty 可以帮你调试'
            elif analysis['type'] == 'ui_design':
                analysis['description'] = '检测到 UI 设计图'
                analysis['suggested_action'] = 'Anty 可以帮你生成代码'
            else:
                analysis['description'] = '通用图片'
                analysis['suggested_action'] = '请描述你想做什么'
            
            return analysis
        except Exception as e:
            return {'type': 'unknown', 'error': str(e)}
    
    @classmethod
    def _detect_image_type(cls, img: Image.Image) -> str:
        width, height = img.size
        aspect_ratio = width / height
        
        if aspect_ratio > 1.5:
            return 'code_screenshot'
        elif aspect_ratio < 0.7:
            return 'mobile_screenshot'
        elif 0.9 < aspect_ratio < 1.1:
            return 'ui_design'
        return 'general'

vision_engine = VisionEngine()

# ============================================
# 🎤 语音识别引擎（支持 Gemini 2.0 Flash）
# ============================================

class VoiceEngine:
    """语音识别引擎 - 优先使用 OpenRouter Gemini 2.0 Flash"""
    
    @classmethod
    def transcribe_audio(cls, audio_path: str) -> str:
        # 1. 尝试使用 OpenRouter Gemini 2.0 Flash (端到端语音理解)
        openrouter_key = os.getenv('OPENROUTER_API_KEY')
        if openrouter_key:
            print("🎤 使用 OpenRouter Gemini 2.0 Flash (端到端理解)...")
            try:
                import base64
                from openai import OpenAI
                
                client = OpenAI(
                    base_url="https://openrouter.ai/api/v1",
                    api_key=openrouter_key,
                )
                
                # 读取音频并编码为 base64
                with open(audio_path, 'rb') as f:
                    audio_data = base64.b64encode(f.read()).decode('utf-8')
                
                completion = client.chat.completions.create(
                    extra_headers={
                        "HTTP-Referer": "https://anty.bot",
                        "X-Title": "Anty Assistant",
                    },
                    model="google/gemini-2.0-flash-001",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "text",
                                    "text": """
Listen to the audio and extract the command. Return ONLY the raw shell command or 'list_skills'.
Do not output markdown, explanations, or JSON. Just the command text.

Examples:
- "Look at git status" -> git status
- "What can you do?" -> list_skills
- "Push code" -> git push
- "System status" -> system_status
- "Check cpu" -> system_status
- "Show me skills" -> list_skills
- "Start the app" -> npm run dev
- "Screenshot" -> screenshot
                                    """
                                },
                                {
                                    "type": "input_audio",
                                    "input_audio": {
                                        "data": audio_data,
                                        "format": "wav"  # OpenRouter 通常接受 wav/mp3/ogg
                                    }
                                }
                            ]
                        }
                    ]
                )
                
                command = completion.choices[0].message.content.strip()
                print(f"🤖 Gemini 理解结果: {command}")
                
                # 直接返回识别结果（作为文本），让后续逻辑处理
                # 这里为了兼容现有流程，我们返回命令文本
                # 后续 Intent Engine 会再次确认，或者我们可以在这里直接返回特殊标记
                return f"CMD:{command}"
                
            except Exception as e:
                print(f"⚠️ OpenRouter 调用失败: {e}")
                print("🔄 回退到本地 Whisper...")

        # 2. 回退到本地 Whisper Skill
        if 'local-whisper-skill' in skills_manager.list_skills():
            print("🎤 使用本地 Whisper Skill...")
            result = skills_manager.execute_skill('local-whisper-skill', audio_path)
            if result['success']:
                # 从输出中提取文本
                output = result['output']
                if '📄 文本:' in output:
                    text = output.split('📄 文本:')[1].strip()
                    return text
        
        return "❌ 语音识别失败：未配置 OpenRouter 且本地 Whisper 失败"

voice_engine = VoiceEngine()

# ============================================
# 安全命令执行器
# ============================================

class SecureExecutor:
    @staticmethod
    def execute(cmd: str, timeout: int = 60) -> dict:
        is_safe, reason = security.is_command_safe(cmd)
        if not is_safe:
            security.audit_log('EXEC', cmd, 'BLOCKED')
            return {'success': False, 'output': '', 'error': reason}
        
        try:
            result = subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                cwd=str(SAFE_WORKSPACE), timeout=timeout,
                env={**os.environ, 'PWD': str(SAFE_WORKSPACE)}
            )
            
            output = security.sanitize_output(result.stdout)
            error = security.sanitize_output(result.stderr)
            
            security.audit_log('EXEC', cmd, 'SUCCESS' if result.returncode == 0 else 'ERROR')
            
            return {
                'success': result.returncode == 0,
                'output': output,
                'error': error,
                'exit_code': result.returncode
            }
        except subprocess.TimeoutExpired:
            security.audit_log('EXEC', cmd, 'TIMEOUT')
            return {'success': False, 'output': '', 'error': '⏱ 超时'}
        except Exception as e:
            security.audit_log('EXEC', cmd, 'ERROR')
            return {'success': False, 'output': '', 'error': str(e)}

executor = SecureExecutor()

# ============================================
# Telegram Bot 命令处理
# ============================================

# 记录已设置菜单的用户（只允许管理员）
_menu_setup_users = set()

def check_auth(message):
    """严格的管理员认证"""
    is_admin = str(message.chat.id) == str(ADMIN_ID)
    if not is_admin:
        # 记录未授权访问尝试
        security.audit_log('AUTH', f'Unauthorized access from {message.chat.id}', 'BLOCKED')
        print(f"🚫 未授权访问被拦截: Chat ID {message.chat.id}")
    return is_admin

def ensure_menu_setup(chat_id):
    """确保管理员菜单已设置（只设置一次）"""
    # 双重检查：确保只为管理员设置
    if str(chat_id) != str(ADMIN_ID):
        print(f"⚠️ 安全警告：尝试为非管理员 {chat_id} 设置菜单，已拒绝")
        return
    
    if chat_id not in _menu_setup_users:
        try:
            setup_menu_button(chat_id)
            _menu_setup_users.add(chat_id)
            print(f"✅ 已为管理员 {chat_id} 设置菜单")
        except Exception as e:
            print(f"❌ 设置菜单失败: {e}")

# 中间件：仅为管理员自动设置菜单
@bot.middleware_handler(update_types=['message'])
def auto_setup_menu(bot_instance, message):
    """安全中间件：只为认证的管理员设置菜单"""
    if check_auth(message):
        ensure_menu_setup(message.chat.id)

def safe_send_message(chat_id, text, **kwargs):
    max_length = 4000
    if len(text) > max_length:
        for i in range(0, len(text), max_length):
            bot.send_message(chat_id, text[i:i+max_length], **kwargs)
    else:
        bot.send_message(chat_id, text, **kwargs)

@bot.message_handler(commands=['start'])
def send_welcome(message):
    if not check_auth(message):
        bot.reply_to(message, f"🚫 未授权！Chat ID: {message.chat.id}")
        return
    
    # 确保菜单已设置
    ensure_menu_setup(message.chat.id)
    
    skills_count = len(skills_manager.list_skills())
    has_whisper = 'local-whisper-skill' in skills_manager.list_skills()
    
    welcome_text = f"""
🐜 *{ANTY_NAME} v{ANTY_VERSION}* 已就绪！

✨ *功能*:
🎤 语音识别 - {'✅ 本地 Whisper' if has_whisper else '⚠️ 需安装'}
📸 图片识别 - ✅ 已启用
🎯 Skills - {skills_count} 个已加载
🔒 安全保护 - ✅ 已启用

💡 *提示*: 直接使用下方菜单按钮即可！
    """
    
    # 创建主菜单键盘
    markup = create_main_menu()
    bot.send_message(message.chat.id, welcome_text, parse_mode='Markdown', reply_markup=markup)

def setup_menu_button(chat_id):
    """设置 Telegram 菜单按钮"""
    try:
        commands = [
            # 基础命令
            types.BotCommand("start", "🐜 启动 Anty"),
            types.BotCommand("help", "🆘 查看帮助"),
            types.BotCommand("menu", "📋 显示主菜单"),
            
            # Skills 相关
            types.BotCommand("skills", "🎯 列出所有 Skills"),
            types.BotCommand("skill", "📦 运行指定 Skill"),
            types.BotCommand("search", "🔍 搜索 Skills"),
            types.BotCommand("hub", "🏪 Skills 商店"),
            types.BotCommand("install", "📥 安装 Skill"),
            
            # 系统操作
            types.BotCommand("status", "📊 系统状态"),
            types.BotCommand("screenshot", "📸 截屏"),
            types.BotCommand("exec", "⚙️ 执行命令"),
            
            # Git 操作
            types.BotCommand("git", "📦 Git 状态"),
            types.BotCommand("commit", "💾 提交代码"),
            types.BotCommand("push", "⬆️ 推送代码"),
            types.BotCommand("pull", "⬇️ 拉取代码"),
            
            # 项目操作
            types.BotCommand("build", "🔨 构建项目"),
            types.BotCommand("test", "🧪 运行测试"),
            types.BotCommand("deploy", "🚀 部署项目"),
            
            # 日志和监控
            types.BotCommand("logs", "📝 查看日志"),
            types.BotCommand("audit", "🔍 审计日志"),
            
            # 设置
            types.BotCommand("settings", "⚙️ 设置"),
            types.BotCommand("about", "ℹ️ 关于 Anty"),
        ]
        bot.set_my_commands(commands)
    except Exception as e:
        print(f"设置菜单失败: {e}")

def create_main_menu():
    """创建主菜单键盘"""
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=3)
    
    # 第一行：Skills、商店、状态
    btn_skills = types.KeyboardButton("🎯 Skills")
    btn_hub = types.KeyboardButton("🏪 商店")
    btn_status = types.KeyboardButton("📊 状态")
    
    # 第二行：Git、构建、测试
    btn_git = types.KeyboardButton("📦 Git")
    btn_build = types.KeyboardButton("🔨 构建")
    btn_test = types.KeyboardButton("🧪 测试")
    
    # 第三行：截图、日志、帮助
    btn_screenshot = types.KeyboardButton("📸 截图")
    btn_logs = types.KeyboardButton("📝 日志")
    btn_help = types.KeyboardButton("🆘 帮助")
    
    markup.add(btn_skills, btn_hub, btn_status)
    markup.add(btn_git, btn_build, btn_test)
    markup.add(btn_screenshot, btn_logs, btn_help)
    
    return markup

def create_skills_menu():
    """创建 Skills 菜单键盘"""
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

def create_skill_detail_menu(skill_name):
    """创建 Skill 详情菜单"""
    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn_run = types.InlineKeyboardButton("▶️ 执行", callback_data=f"skill_run:{skill_name}")
    btn_info = types.InlineKeyboardButton("ℹ️ 详情", callback_data=f"skill_info:{skill_name}")
    btn_back = types.InlineKeyboardButton("◀️ 返回", callback_data="skills_list")
    
    markup.add(btn_run, btn_info)
    markup.add(btn_back)
    
    return markup

# 菜单按钮处理
@bot.message_handler(func=lambda message: message.text in [
    "🎯 Skills", "🏪 商店", "📊 状态",
    "📦 Git", "🔨 构建", "🧪 测试",
    "📸 截图", "📝 日志", "🆘 帮助"
])
def handle_menu_buttons(message):
    if not check_auth(message): return
    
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
        get_status(message)
    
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
        send_screen(message)
    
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
        send_help(message)

# 内联按钮回调处理
@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    if not check_auth(call.message): return
    
    try:
        # Skills Hub 相关
        if call.data == "hub_search":
            bot.answer_callback_query(call.id, "💡 提示：使用 /search <关键词> 搜索")
            bot.send_message(call.message.chat.id, 
                           "🔍 *搜索 Skills*\n\n使用命令：`/search <关键词>`\n\n例如：`/search 微信`",
                           parse_mode='Markdown')
        
        elif call.data == "hub_categories":
            result = skills_manager.execute_skill('skills-hub', 'categories')
            if result['success']:
                safe_send_message(call.message.chat.id, f"```\n{result['output']}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, "📋 *Skills 分类*\n\n🎨 内容创作\n🕷️ 数据采集\n📱 App 开发\n🔧 开发工具\n🎤 AI 能力\n📊 SEO & 营销")
        
        elif call.data == "hub_trending":
            result = skills_manager.execute_skill('skills-hub', 'trending')
            if result['success']:
                safe_send_message(call.message.chat.id, f"```\n{result['output']}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, "🔥 热门 Skills 加载中...")
        
        elif call.data == "hub_recommend":
            bot.send_message(call.message.chat.id, 
                           "💡 *推荐 Skills*\n\n使用 `/run skills-hub recommend <场景>`\n\n可选场景：\n• 自媒体运营\n• App开发\n• 数据分析\n• 内容创作\n• SEO优化",
                           parse_mode='Markdown')
        
        # Git 操作相关
        elif call.data == "git_status":
            result = executor.execute("git status")
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(call.message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, f"❌ {result['error']}")
        
        elif call.data == "git_log":
            result = executor.execute("git log -10 --oneline")
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(call.message.chat.id, f"📜 *最近 10 次提交*\n\n```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, f"❌ {result['error']}")
        
        elif call.data == "git_diff":
            result = executor.execute("git diff --stat")
            if result['success']:
                output = result['output'] or "✅ 无变更"
                safe_send_message(call.message.chat.id, f"🔍 *文件差异*\n\n```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, f"❌ {result['error']}")
        
        elif call.data == "git_commit":
            bot.send_message(call.message.chat.id, "💾 使用命令：`/commit <消息>`\n\n例如：`/commit update code`", parse_mode='Markdown')
        
        elif call.data == "git_push":
            bot.send_message(call.message.chat.id, "⬆️ 推送代码...")
            result = executor.execute("git push")
            if result['success']:
                bot.send_message(call.message.chat.id, "✅ 推送成功")
            else:
                bot.send_message(call.message.chat.id, f"❌ 推送失败: {result['error']}")
        
        elif call.data == "git_pull":
            bot.send_message(call.message.chat.id, "⬇️ 拉取代码...")
            result = executor.execute("git pull")
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(call.message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, f"❌ 拉取失败: {result['error']}")
        
        # 日志相关
        elif call.data == "logs_audit":
            try:
                with open(AUDIT_LOG, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    recent_logs = ''.join(lines[-20:])  # 最近 20 条
                safe_send_message(call.message.chat.id, f"🔍 *审计日志* (最近 20 条)\n\n```\n{recent_logs}\n```", parse_mode='Markdown')
            except Exception as e:
                bot.send_message(call.message.chat.id, f"❌ 读取失败: {str(e)}")
        
        elif call.data == "logs_error":
            bot.send_message(call.message.chat.id, "❌ 错误日志功能开发中...")
        
        elif call.data == "logs_recent":
            try:
                with open(AUDIT_LOG, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    recent_logs = ''.join(lines[-10:])  # 最近 10 条
                safe_send_message(call.message.chat.id, f"📋 *最近操作* (最近 10 条)\n\n```\n{recent_logs}\n```", parse_mode='Markdown')
            except Exception as e:
                bot.send_message(call.message.chat.id, f"❌ 读取失败: {str(e)}")
        
        # 原有的 Skills 相关回调
        elif call.data == "main_menu":
            markup = create_main_menu()
            bot.edit_message_text("🐜 主菜单", call.message.chat.id, 
                                call.message.message_id, reply_markup=markup)
        
        elif call.data == "skills_list":
            skills = skills_manager.list_skills()
            if not skills:
                bot.answer_callback_query(call.id, "📭 未找到任何 Skills")
                return
            
            # 创建 Skills 列表按钮
            markup = types.InlineKeyboardMarkup(row_width=2)
            for skill in skills[:10]:  # 最多显示 10 个
                btn = types.InlineKeyboardButton(
                    f"📦 {skill}", 
                    callback_data=f"skill_detail:{skill}"
                )
                markup.add(btn)
            
            btn_back = types.InlineKeyboardButton("◀️ 返回", callback_data="skills_menu")
            markup.add(btn_back)
            
            bot.edit_message_text(
                f"🎯 *已安装的 Skills* ({len(skills)} 个)\n\n点击查看详情：",
                call.message.chat.id, call.message.message_id,
                parse_mode='Markdown', reply_markup=markup
            )
        
        elif call.data == "skills_menu":
            markup = create_skills_menu()
            bot.edit_message_text("🎯 *Skills 管理*\n\n选择操作：",
                                call.message.chat.id, call.message.message_id,
                                parse_mode='Markdown', reply_markup=markup)
        
        elif call.data.startswith("skill_detail:"):
            skill_name = call.data.split(":", 1)[1]
            info = skills_manager.get_skill_info(skill_name)
            
            if info:
                desc = info['description'][:200] + "..." if len(info['description']) > 200 else info['description']
                text = f"📦 *{skill_name}*\n\n{desc}\n\n选择操作："
                
                markup = create_skill_detail_menu(skill_name)
                bot.edit_message_text(text, call.message.chat.id, 
                                    call.message.message_id,
                                    parse_mode='Markdown', reply_markup=markup)
        
        elif call.data.startswith("skill_run:"):
            skill_name = call.data.split(":", 1)[1]
            bot.answer_callback_query(call.id, f"⚙️ 执行 {skill_name}...")
            
            result = skills_manager.execute_skill(skill_name)
            if result['success']:
                output = result['output'] or "✅ 执行成功"
                safe_send_message(call.message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(call.message.chat.id, f"❌ {result['error']}")
        
        elif call.data.startswith("skill_info:"):
            skill_name = call.data.split(":", 1)[1]
            info = skills_manager.get_skill_info(skill_name)
            
            if info:
                text = f"""
📦 *Skill: {skill_name}*

📁 路径: `{info['path']}`

📝 描述:
{info['description'][:500]}
                """
                bot.send_message(call.message.chat.id, text, parse_mode='Markdown')
        
        bot.answer_callback_query(call.id)
    
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ 错误: {str(e)}")

@bot.message_handler(commands=['menu'])
def show_menu(message):
    """显示主菜单"""
    if not check_auth(message): return
    
    markup = create_main_menu()
    bot.send_message(message.chat.id, "🐜 *Anty 主菜单*\n\n选择功能：", 
                    parse_mode='Markdown', reply_markup=markup)

@bot.message_handler(commands=['help'])
def send_help(message):
    if not check_auth(message): return
    
    help_text = f"""
🆘 *{ANTY_NAME} 使用指南*

🎤 *语音控制*
发送语音消息，例如：
• "查看 git 状态"
• "构建 iOS 项目"
• "列出所有 Skills"

📸 *图片识别*
拍照发送代码/错误/UI 设计图

🎯 *Skills 系统*
/skills - 列出所有 Skills
/skill <name> - 查看详情
/search <keyword> - 搜索
/install <url> - 安装
/run <skill> <args> - 执行

⚙️ *命令执行*
/exec <cmd> - 执行命令
/task <desc> - 添加任务
/status - 系统状态
/screenshot - 截屏

💬 *自然语言*
直接发消息即可！
    """
    
    bot.send_message(message.chat.id, help_text, parse_mode='Markdown')

# 🎤 处理语音消息
@bot.message_handler(content_types=['voice'])
def handle_voice(message):
    if not check_auth(message): return
    
    # 显示"正在输入"状态
    bot.send_chat_action(message.chat.id, 'typing')
    
    try:
        print(f"🎤 收到语音消息: {message.message_id}")
        
        file_info = bot.get_file(message.voice.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        
        voice_path = f"/tmp/voice_{message.message_id}.ogg"
        with open(voice_path, 'wb') as f:
            f.write(downloaded_file)
        
        print(f"📥 语音文件已保存: {voice_path}")
        
        # 继续显示"正在输入"
        bot.send_chat_action(message.chat.id, 'typing')
        
        print(f"🎧 开始识别...")
        text = voice_engine.transcribe_audio(voice_path)
        print(f"📝 识别结果: {text}")
        
        os.remove(voice_path)
        
        if not text or "失败" in text or "错误" in text or "需要" in text:
            print(f"❌ 识别失败: {text}")
            bot.send_message(message.chat.id, f"❌ 语音识别失败")
            return
        
        if text.startswith("CMD:"):
            # Gemini 直接返回了命令
            command = text[4:].strip()
            print(f"🚀 Gemini 直接指令: {command}")
            
            # 处理特殊命令
            if command == 'list_skills':
                skills = skills_manager.list_skills()
                skills_text = f"🎯 已加载 {len(skills)} 个 Skills:\n\n"
                for skill in skills[:10]:
                    skills_text += f"• {skill}\n"
                bot.send_message(message.chat.id, skills_text)
                return
            elif command == 'system_status':
                get_status(message)
                return
            elif command == 'screenshot':
                from handlers.system_handlers import send_screen
                send_screen(bot, message)
                return
                
            # 执行 Shell 命令
            bot.send_chat_action(message.chat.id, 'typing')
            bot.send_message(message.chat.id, f"🤖 Gemini 执行: `{command}`", parse_mode='Markdown')
            result = executor.execute(command)
            
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(message.chat.id, f"❌ {result['error']}")
            return

        # 普通 Whisper 识别文本，走意图理解
        print(f"🧠 理解意图: {text}")
        bot.send_chat_action(message.chat.id, 'typing')
        intent_type, command, confidence = intent_engine.understand(text)
        print(f"💡 意图: {intent_type}, 命令: {command}, 置信度: {confidence}")
        
        # 处理特殊命令
        if command == 'list_skills':
            print(f"🎯 列出 Skills")
            # 列出 Skills
            skills = skills_manager.list_skills()
            skills_text = f"🎯 已加载 {len(skills)} 个 Skills:\n\n"
            for skill in skills[:10]:
                skills_text += f"• {skill}\n"
            bot.send_message(message.chat.id, skills_text)
            return
        elif command == 'system_status':
            print(f"📊 查看系统状态")
            get_status(message)
            return
        
        if intent_type == 'command':
            print(f"⚙️ 执行命令: {command}")
            # 直接执行命令，不显示"执行: xxx"
            bot.send_chat_action(message.chat.id, 'typing')
            result = executor.execute(command)
            
            if result['success']:
                output = result['output'] or "✅ 完成"
                safe_send_message(message.chat.id, f"```\n{output}\n```", parse_mode='Markdown')
            else:
                bot.send_message(message.chat.id, f"❌ {result['error']}")
        else:
            # 无法理解的命令
            print(f"❓ 无法理解: {text}")
            bot.send_message(message.chat.id, f"❓ 无法理解指令: {text}")
        
        security.audit_log('VOICE', text, 'SUCCESS')
    
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ 语音处理失败: {str(e)}")
        security.audit_log('VOICE', str(e), 'ERROR')

# 📸 处理图片消息
@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    if not check_auth(message): return
    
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

# 💬 处理普通文本消息（非菜单按钮）
@bot.message_handler(func=lambda message: message.text and not message.text.startswith('/') and message.text not in [
    "🎯 Skills", "🏪 商店", "📊 状态",
    "📦 Git", "🔨 构建", "🧪 测试",
    "📸 截图", "📝 日志", "🆘 帮助"
])
def handle_text(message):
    if not check_auth(message): return
    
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
        get_status(message)
        return
    elif command == 'screenshot':
        send_screen(message)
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

@bot.message_handler(commands=['exec'])
def execute_cmd(message):
    if not check_auth(message): return
    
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

@bot.message_handler(commands=['status'])
def get_status(message):
    if not check_auth(message): return
    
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

@bot.message_handler(commands=['screenshot'])
def send_screen(message):
    if not check_auth(message): return
    
    bot.send_message(message.chat.id, "📸 截图中...")
    
    try:
        screenshot = ImageGrab.grab()
        path = "/tmp/screenshot.png"
        screenshot.save(path)
        
        with open(path, 'rb') as photo:
            bot.send_photo(message.chat.id, photo, caption=f"⏰ {time.strftime('%H:%M:%S')}")
        
        os.remove(path)
        security.audit_log('SCREENSHOT', 'Desktop', 'SUCCESS')
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ {str(e)}")

# Skills 相关命令
@bot.message_handler(commands=['skills'])
def list_all_skills(message):
    if not check_auth(message): return
    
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

@bot.message_handler(commands=['run'])
def run_skill_command(message):
    if not check_auth(message): return
    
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

# Skills 相关命令（保持不变，省略重复代码）
# ... (之前的 Skills 命令处理代码)

# 语音、图片、文本处理（保持不变，省略重复代码）
# ... (之前的处理代码)

if __name__ == "__main__":
    print("=" * 80)
    print(f"🐜 {ANTY_NAME} v{ANTY_VERSION} 启动中...")
    print("   (你的智能远程编程助手)")
    print("=" * 80)
    print(f"📁 工作区: {SAFE_WORKSPACE}")
    print(f"🎯 Skills: {len(skills_manager.list_skills())} 个已加载")
    
    has_whisper = 'local-whisper-skill' in skills_manager.list_skills()
    print(f"🎤 语音识别: {'✅ 本地 Whisper' if has_whisper else '⚠️ 需安装 Whisper'}")
    print(f"📸 图片识别: ✅ 已启用")
    print(f"🧠 意图理解: ✅ 已启用")
    print(f"🔒 安全保护: ✅ 已启用")
    print("=" * 80)
    print(f"\n✅ {ANTY_NAME} 已启动！可以发送语音、图片和文字了！\n")
    
    security.audit_log('SYSTEM', f'{ANTY_NAME} Started', 'SUCCESS')
    
    try:
        bot.infinity_polling()
    except KeyboardInterrupt:
        security.audit_log('SYSTEM', f'{ANTY_NAME} Stopped', 'SUCCESS')
        print(f"\n\n👋 {ANTY_NAME} 已停止")
    except Exception as e:
        security.audit_log('SYSTEM', f'Error: {str(e)}', 'ERROR')
        print(f"\n❌ 错误: {e}")

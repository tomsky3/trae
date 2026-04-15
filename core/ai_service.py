import requests
import json
import base64
from typing import Optional, List, Dict, Any
from core.config_manager import config

class QwenAI:
    def __init__(self):
        self.api_key = config.get('ai.api_key', '')
        self.api_url = config.get('ai.api_url', '')
        self.model = config.get('ai.model', 'qwen3.5-omni-plus')
        self.max_tokens = config.get('ai.max_tokens', 150)
        self.temperature = config.get('ai.temperature', 0.8)
        self.request_interval = config.get('ai.request_interval', 2.0)
        self._last_request_time = 0
    
    def _check_rate_limit(self):
        import time
        current_time = time.time()
        time_since_last = current_time - self._last_request_time
        if time_since_last < self.request_interval:
            time.sleep(self.request_interval - time_since_last)
        self._last_request_time = time.time()
    
    def analyze_gameplay(self, image_base64: str, 
                         character_personality: Optional[Dict[str, Any]] = None,
                         context: Optional[str] = None) -> Optional[str]:
        self._check_rate_limit()
        
        if not self.api_key:
            return "请先配置API密钥"
        
        try:
            personality_prompt = ""
            if character_personality:
                name = character_personality.get('name', 'AI')
                style = character_personality.get('style', '幽默')
                catchphrases = character_personality.get('catchphrases', [])
                personality_prompt = f"""
你是一个游戏解说角色，名叫{name}。
你的解说风格是：{style}。
你的口头禅包括：{', '.join(catchphrases) if catchphrases else '无'}。
"""
            
            system_prompt = f"""{personality_prompt}
你是一个游戏解说AI，需要根据游戏画面生成简短的弹幕评论。

要求：
1. 评论要简短有力，符合B站弹幕风格
2. 使用网络流行语和游戏术语
3. 可以使用表情符号增强表达
4. 根据画面表现给出不同评价（如：帅、菜、拉完了、神之一手等）
5. 每次只输出一条评论，不要重复
6. 评论要生动有趣，符合弹幕文化

示例输出格式：
- "帅！这波操作666"
- "菜，这都能失误"
- "拉完了😂"
- "神之一手！"
- "这也太强了吧！"
"""
            
            user_message = {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{image_base64}"
                        }
                    }
                ]
            }
            
            if context:
                user_message["content"].append({
                    "type": "text",
                    "text": f"上下文信息：{context}"
                })
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    user_message
                ],
                "max_tokens": self.max_tokens,
                "temperature": self.temperature
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            comment = result['choices'][0]['message']['content'].strip()
            
            return comment
            
        except requests.exceptions.RequestException as e:
            print(f"AI API请求错误: {e}")
            return None
        except Exception as e:
            print(f"AI分析错误: {e}")
            return None
    
    def test_connection(self) -> Dict[str, Any]:
        try:
            test_prompt = "你好，请回复'连接成功'"
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": test_prompt}],
                "max_tokens": 50
            }
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            response = requests.post(self.api_url, json=payload, headers=headers, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "message": "连接成功",
                    "response": result['choices'][0]['message']['content']
                }
            else:
                return {
                    "success": False,
                    "message": f"连接失败: HTTP {response.status_code}",
                    "error": response.text
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": "连接失败",
                "error": str(e)
            }
    
    def set_api_key(self, api_key: str):
        self.api_key = api_key
        config.set('ai.api_key', api_key)
    
    def set_model(self, model: str):
        self.model = model
        config.set('ai.model', model)

import json
import os
from typing import Dict, Any, Optional

class ConfigManager:
    _instance = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._config:
            self.base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.config_dir = os.path.join(self.base_dir, 'config')
            self._load_default_config()
    
    def _load_default_config(self):
        default_config_path = os.path.join(self.config_dir, 'settings.json')
        if os.path.exists(default_config_path):
            with open(default_config_path, 'r', encoding='utf-8') as f:
                self._config = json.load(f)
        else:
            self._config = self._get_default_settings()
            self._save_config()
    
    def _get_default_settings(self) -> Dict[str, Any]:
        return {
            "ai": {
                "api_key": "",
                "model": "qwen3.5-omni-plus",
                "api_url": "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                "max_tokens": 150,
                "temperature": 0.8,
                "request_interval": 2.0
            },
            "danmaku": {
                "max_on_screen": 50,
                "speed_range": [100, 300],
                "font_size_range": [16, 28],
                "colors": ["#FF0000", "#00FF00", "#0000FF", "#FFFF00", "#FF00FF", "#00FFFF", "#FFA500", "#FF69B4"],
                "density_control": {
                    "min_per_batch": 3,
                    "max_per_batch": 8,
                    "interval_range": [1.5, 4.0]
                },
                "history_pool_size": 200,
                "cooldown_seconds": 30,
                "hot_word_window": 60
            },
            "screen": {
                "capture_interval": 1.0,
                "region": null,
                "quality": 85
            },
            "overlay": {
                "opacity": 0.9,
                "position": "top",
                "height_ratio": 0.7
            },
            "character": {
                "current": "default",
                "personalities": {}
            },
            "plugins": {
                "enabled": [],
                "game_adapter": "generic"
            }
        }
    
    def _save_config(self):
        os.makedirs(self.config_dir, exist_ok=True)
        config_path = os.path.join(self.config_dir, 'settings.json')
        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)
    
    def get(self, key: str, default: Any = None) -> Any:
        keys = key.split('.')
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value
    
    def set(self, key: str, value: Any):
        keys = key.split('.')
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value
        self._save_config()
    
    def get_all(self) -> Dict[str, Any]:
        return self._config.copy()
    
    def load_character_config(self, character_name: str) -> Optional[Dict[str, Any]]:
        char_path = os.path.join(self.config_dir, 'characters', f'{character_name}.json')
        if os.path.exists(char_path):
            with open(char_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None
    
    def save_character_config(self, character_name: str, config: Dict[str, Any]):
        char_dir = os.path.join(self.config_dir, 'characters')
        os.makedirs(char_dir, exist_ok=True)
        char_path = os.path.join(char_dir, f'{character_name}.json')
        with open(char_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, ensure_ascii=False, indent=2)

config = ConfigManager()

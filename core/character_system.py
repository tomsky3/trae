import json
import os
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
from core.config_manager import config

@dataclass
class CharacterPersonality:
    name: str
    style: str  # 幽默、毒舌、鼓励、专业等
    catchphrases: List[str]
    vocabulary: List[str]
    response_patterns: Dict[str, List[str]]
    emoji_preferences: List[str]
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CharacterPersonality':
        return cls(**data)

class CharacterManager:
    _instance = None
    _characters: Dict[str, CharacterPersonality] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._characters:
            self._load_default_characters()
    
    def _load_default_characters(self):
        default_chars_dir = os.path.join(config.config_dir, 'characters')
        
        default_personalities = {
            "default": CharacterPersonality(
                name="默认AI",
                style="幽默",
                catchphrases=["666", "厉害了", "这波啊"],
                vocabulary=["帅", "菜", "拉", "神", "牛"],
                response_patterns={
                    "good_play": ["帅！", "这波操作666", "太强了吧", "神之一手！"],
                    "bad_play": ["菜", "这都能失误？", "拉完了😂", "这操作..."],
                    "normal_play": ["还行", "一般般", "中规中矩"]
                },
                emoji_preferences=["😂", "🔥", "⭐", "💪"],
                description="默认的幽默风格解说"
            ),
            
            "tsundere": CharacterPersonality(
                name="傲娇解说",
                style="傲娇",
                catchphrases=["才、才不是为你加油呢！", "哼，勉强认可你"],
                vocabulary=["笨蛋", "还不错啦", "稍微有点厉害"],
                response_patterns={
                    "good_play": ["哼，也就一般般吧...", "才、才不是夸你呢！", "勉强给你点个赞"],
                    "bad_play": ["真是的，这么菜", "笨蛋！连这个都不会？", "看不下去了..."],
                    "normal_play": ["就这样吧", "普普通通"]
                },
                emoji_preferences=["😤", "💢", "😳", "✨"],
                description="傲娇风格的解说角色"
            ),
            
            "enthusiastic": CharacterPersonality(
                name="热血解说",
                style="热血",
                catchphrases=["燃烧吧！！！", "这就是实力！", "太燃了！！！"],
                vocabulary=["燃", "炸裂", "无敌", "巅峰"],
                response_patterns={
                    "good_play": ["燃爆了！！！🔥🔥🔥", "这是什么神仙操作！！！", "无敌！！！！"],
                    "bad_play": ["别灰心！再来一次！", "失败是成功之母！", "相信你自己！！！"],
                    "normal_play": ["稳住！", "保持节奏！", "继续加油！"]
                },
                emoji_preferences=["🔥", "💪", "⚡", "🎯"],
                description="热血沸腾的解说风格"
            ),
            
            "salty": CharacterPersonality(
                name="毒舌解说",
                style="毒舌",
                catchphrases=["就这？", "我上我也行", "建议退游"],
                vocabulary=["菜鸡", "下饭", "送人头", "混子"],
                response_patterns={
                    "good_play": ["终于像个样子了", "难得不菜", "太阳打西边出来了？"],
                    "bad_play": ["就这？？？", "我奶奶都比你会玩", "建议卸载游戏"],
                    "normal_play": ["平平无奇", "毫无亮点"]
                },
                emoji_preferences=["🙄", "😒", "💀", "🤡"],
                description="毒舌吐槽风格的解说"
            )
        }
        
        for char_name, personality in default_personalities.items():
            self._characters[char_name] = personality
            
            char_path = os.path.join(default_chars_dir, f'{char_name}.json')
            if not os.path.exists(char_path):
                config.save_character_config(char_name, personality.to_dict())
    
    def get_character(self, name: str) -> Optional[CharacterPersonality]:
        return self._characters.get(name)
    
    def get_current_character(self) -> Optional[CharacterPersonality]:
        current_name = config.get('character.current', 'default')
        return self.get_character(current_name)
    
    def set_current_character(self, name: str):
        if name in self._characters:
            config.set('character.current', name)
            return True
        return False
    
    def get_all_characters(self) -> Dict[str, CharacterPersonality]:
        return self._characters.copy()
    
    def get_character_names(self) -> List[str]:
        return list(self._characters.keys())
    
    def create_custom_character(self, name: str, **kwargs) -> bool:
        if name in self._characters:
            return False
        
        character = CharacterPersonality(
            name=name,
            style=kwargs.get('style', '自定义'),
            catchphrases=kwargs.get('catchphrases', []),
            vocabulary=kwargs.get('vocabulary', []),
            response_patterns=kwargs.get('response_patterns', {}),
            emoji_preferences=kwargs.get('emoji_preferences', []),
            description=kwargs.get('description', '')
        )
        
        self._characters[name] = character
        config.save_character_config(name, character.to_dict())
        return True
    
    def delete_custom_character(self, name: str) -> bool:
        if name in ['default', 'tsundere', 'enthusiastic', 'salty']:
            return False
        
        if name in self._characters:
            del self._characters[name]
            
            char_path = os.path.join(config.config_dir, 'characters', f'{name}.json')
            if os.path.exists(char_path):
                os.remove(char_path)
            return True
        
        return False

character_manager = CharacterManager()

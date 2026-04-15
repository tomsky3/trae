import random
import time
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from collections import deque

@dataclass
class DanmakuItem:
    text: str
    x: float
    y: float
    speed: float
    color: str
    font_size: int
    opacity: float = 1.0
    timestamp: float = 0.0
    is_alive: bool = True
    
class DanmakuEngine:
    def __init__(self):
        self.danmaku_items: List[DanmakuItem] = []
        self.colors = config.get('danmaku.colors', [
            "#FF0000", "#00FF00", "#0000FF", "#FFFF00", 
            "#FF00FF", "#00FFFF", "#FFA500", "#FF69B4"
        ])
        
        # 优化速度范围，让滚动更平滑
        self.speed_range = config.get('danmaku.speed_range', [80, 200])
        self.font_size_range = config.get('danmaku.font_size_range', [18, 32])
        self.max_on_screen = config.get('danmaku.max_on_screen', 50)
        
        density_config = config.get('danmaku.density_control', {})
        self.min_per_batch = density_config.get('min_per_batch', 3)
        self.max_per_batch = density_config.get('max_per_batch', 8)
        self.interval_range = density_config.get('interval_range', [1.5, 4.0])
        
        self.history_pool: deque = deque(maxlen=config.get('danmaku.history_pool_size', 200))
        self.recent_comments: deque = deque(maxlen=50)
        self.hot_words: Dict[str, int] = {}
        self.hot_word_window = config.get('danmaku.hot_word_window', 60)
        self.cooldown_seconds = config.get('danmaku.cooldown_seconds', 30)
        self._comment_timestamps: Dict[str, float] = {}
        
        self._screen_width = 1920
        self._screen_height = 1080
        
        # 弹幕显示区域配置（屏幕上1/3区域）
        self._top_margin = 20           # 距离顶部的边距
        self._display_ratio = 0.33      # 显示区域占屏幕高度的比例（上1/3）
        self._row_height = 40           # 每行弹幕的高度间隔
        
    def set_screen_size(self, width: int, height: int):
        self._screen_width = width
        self._screen_height = height
    
    def get_display_area(self) -> Tuple[int, int]:
        """返回弹幕显示区域的Y坐标范围 (top, bottom)"""
        top = self._top_margin
        bottom = int(self._screen_height * self._display_ratio)
        return (top, bottom)
    
    def generate_danmaku(self, texts: List[str]) -> List[DanmakuItem]:
        new_items = []
        
        # 获取显示区域
        top, bottom = self.get_display_area()
        
        for text in texts:
            if not self._should_show(text):
                continue
            
            processed_text = self._process_text(text)
            
            # 在屏幕上1/3区域内生成弹幕
            y_position = random.randint(top, bottom)
            
            item = DanmakuItem(
                text=processed_text,
                x=self._screen_width + random.randint(50, 150),
                y=y_position,
                speed=random.uniform(*self.speed_range),
                color=random.choice(self.colors),
                font_size=random.randint(*self.font_size_range),
                opacity=1.0,
                timestamp=time.time()
            )
            
            new_items.append(item)
            self._track_comment(text)
            self.history_pool.append(text)
            self._update_hot_words(text)
        
        return new_items
    
    def _should_show(self, text: str) -> bool:
        current_time = time.time()
        
        if text in self._comment_timestamps:
            last_time = self._comment_timestamps[text]
            if current_time - last_time < self.cooldown_seconds:
                return False
        
        similar_count = sum(1 for recent in self.recent_comments 
                          if self._similarity(text, recent) > 0.7)
        if similar_count >= 2:
            return False
        
        return len([d for d in self.danmaku_items if d.is_alive]) < self.max_on_screen
    
    def _similarity(self, text1: str, text2: str) -> float:
        if not text1 or not text2:
            return 0.0
        
        common_chars = len(set(text1) & set(text2))
        max_len = max(len(text1), len(text2))
        
        if max_len == 0:
            return 0.0
        
        similarity = common_chars / max_len
        
        exact_match = 1.0 if text1 == text2 else 0.0
        contains = 1.0 if (text1 in text2 or text2 in text1) else 0.0
        
        return max(similarity * 0.5 + exact_match * 0.3 + contains * 0.2, 0.0)
    
    def _process_text(self, text: str) -> str:
        emojis = ['😂', '🤣', '😭', '💪', '🔥', '⭐', '🎮', '👍', '❤️', '✨']
        
        if random.random() < 0.15 and '拉' in text:
            text += random.choice([' 😂', ' 🤣'])
        elif random.random() < 0.12 and ('帅' in text or '神' in text):
            text += random.choice([' 🔥', ' ⭐', ' 💪'])
        elif random.random() < 0.1:
            text += random.choice(emojis)
        
        prefixes = ['', '', '', '', '！', '！！']
        text = random.choice(prefixes) + text
        
        return text
    
    def _track_comment(self, text: str):
        current_time = time.time()
        self._comment_timestamps[text] = current_time
        self.recent_comments.append(text)
    
    def _update_hot_words(self, text: str):
        words = ['神之一手', '拉完了', '帅', '菜', '666', '牛逼', '厉害']
        for word in words:
            if word in text:
                if word not in self.hot_words:
                    self.hot_words[word] = 0
                self.hot_words[word] += 1
                
        current_time = time.time()
        expired_keys = [k for k, v in self._comment_timestamps.items() 
                       if current_time - v > self.hot_word_window]
        for k in expired_keys:
            if k in self.hot_words:
                del self.hot_words[k]
    
    def get_hot_words(self) -> List[Tuple[str, int]]:
        sorted_words = sorted(self.hot_words.items(), key=lambda x: x[1], reverse=True)
        return sorted_words[:10]
    
    def update_positions(self, dt: float):
        for item in self.danmaku_items:
            if item.is_alive:
                item.x -= item.speed * dt
                
                if item.x < -len(item.text) * item.font_size * 0.6:
                    item.is_alive = False
        
        self.danmaku_items = [d for d in self.danmaku_items if d.is_alive]
    
    def get_batch_count(self) -> int:
        return random.randint(self.min_per_batch, self.max_per_batch)
    
    def get_next_interval(self) -> float:
        return random.uniform(*self.interval_range)
    
    def clear_all(self):
        self.danmaku_items.clear()
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "current_on_screen": len(self.danmaku_items),
            "total_in_history": len(self.history_pool),
            "hot_words": self.get_hot_words(),
            "recent_unique": len(set(self.recent_comments)),
            "display_area": self.get_display_area()
        }

from core.config_manager import config

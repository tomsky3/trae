import time
from typing import Dict, Any, List, Tuple
from collections import deque, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta

@dataclass
class DanmakuStats:
    timestamp: float
    count: int
    hot_words: List[Tuple[str, int]]
    avg_speed: float
    avg_font_size: float

class StatsManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not hasattr(self, '_initialized'):
            self._initialized = True
            self._start_time = time.time()
            self._total_danmaku_count = 0
            self._danmaku_history: deque = deque(maxlen=3600)  # 1小时历史
            self._minute_stats: deque = deque(maxlen=1440)  # 24小时分钟统计
            self._word_frequency: defaultdict = defaultdict(int)
            self._character_usage: defaultdict = defaultdict(int)
            self._scene_distribution: defaultdict = defaultdict(int)
            
            self._current_minute_count = 0
            self._current_minute_start = time.time()
            
            self._last_minute_update = time.time()
    
    def record_danmaku(self, text: str, character_name: str, 
                      speed: float, font_size: int, scene: str = "unknown"):
        self._total_danmaku_count += 1
        self._current_minute_count += 1
        self._character_usage[character_name] += 1
        self._scene_distribution[scene] += 1
        
        words = self._extract_words(text)
        for word in words:
            self._word_frequency[word] += 1
        
        self._danmaku_history.append({
            'timestamp': time.time(),
            'text': text,
            'character': character_name,
            'speed': speed,
            'font_size': font_size,
            'scene': scene
        })
        
        self._check_minute_update()
    
    def _extract_words(self, text: str) -> List[str]:
        common_words = ['帅', '菜', '拉', '神', '牛', '666', '牛逼', '厉害', 
                       '燃', '炸', '强', '弱', '秀', '送', '混', '菜鸡']
        found_words = []
        for word in common_words:
            if word in text:
                found_words.append(word)
        return found_words
    
    def _check_minute_update(self):
        current_time = time.time()
        if current_time - self._current_minute_start >= 60:
            self._update_minute_stats()
            self._current_minute_count = 0
            self._current_minute_start = current_time
    
    def _update_minute_stats(self):
        stats = DanmakuStats(
            timestamp=time.time(),
            count=self._current_minute_count,
            hot_words=self._get_top_words(5),
            avg_speed=self._get_avg_speed(),
            avg_font_size=self._get_avg_font_size()
        )
        self._minute_stats.append(stats)
    
    def _get_avg_speed(self) -> float:
        if not self._danmaku_history:
            return 0.0
        
        recent = list(self._danmaku_history)[-60:]
        if not recent:
            return 0.0
        
        speeds = [d['speed'] for d in recent]
        return sum(speeds) / len(speeds) if speeds else 0.0
    
    def _get_avg_font_size(self) -> float:
        if not self._danmaku_history:
            return 0.0
        
        recent = list(self._danmaku_history)[-60:]
        if not recent:
            return 0.0
        
        sizes = [d['font_size'] for d in recent]
        return sum(sizes) / len(sizes) if sizes else 0.0
    
    def _get_top_words(self, limit: int = 10) -> List[Tuple[str, int]]:
        sorted_words = sorted(self._word_frequency.items(), 
                            key=lambda x: x[1], reverse=True)
        return sorted_words[:limit]
    
    def get_total_count(self) -> int:
        return self._total_danmaku_count
    
    def get_uptime(self) -> float:
        return time.time() - self._start_time
    
    def get_per_minute_rate(self) -> float:
        uptime = self.get_uptime()
        if uptime == 0:
            return 0.0
        return self._total_danmaku_count / (uptime / 60)
    
    def get_minute_history(self, minutes: int = 60) -> List[DanmakuStats]:
        return list(self._minute_stats)[-minutes:]
    
    def get_hourly_stats(self) -> Dict[str, Any]:
        recent_stats = list(self._minute_stats)[-60:]
        if not recent_stats:
            return {
                'total': 0,
                'avg_per_minute': 0.0,
                'max_per_minute': 0,
                'min_per_minute': 0
            }
        
        counts = [s.count for s in recent_stats]
        return {
            'total': sum(counts),
            'avg_per_minute': sum(counts) / len(counts),
            'max_per_minute': max(counts),
            'min_per_minute': min(counts)
        }
    
    def get_word_frequency(self, limit: int = 20) -> List[Tuple[str, int]]:
        return self._get_top_words(limit)
    
    def get_character_usage(self) -> Dict[str, int]:
        return dict(self._character_usage)
    
    def get_scene_distribution(self) -> Dict[str, int]:
        return dict(self._scene_distribution)
    
    def get_hot_words(self, limit: int = 10) -> List[Tuple[str, int]]:
        return self._get_top_words(limit)
    
    def get_recent_danmaku(self, count: int = 50) -> List[Dict[str, Any]]:
        return list(self._danmaku_history)[-count:]
    
    def get_peak_time(self, minutes: int = 60) -> Tuple[float, int]:
        stats = self.get_minute_history(minutes)
        if not stats:
            return (0.0, 0)
        
        peak = max(stats, key=lambda s: s.count)
        return (peak.timestamp, peak.count)
    
    def get_summary(self) -> Dict[str, Any]:
        uptime = self.get_uptime()
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        
        return {
            'uptime': f"{hours:02d}:{minutes:02d}:{seconds:02d}",
            'total_danmaku': self._total_danmaku_count,
            'per_minute_rate': round(self.get_per_minute_rate(), 2),
            'hourly_stats': self.get_hourly_stats(),
            'top_words': self.get_hot_words(5),
            'character_usage': self.get_character_usage(),
            'scene_distribution': self.get_scene_distribution(),
            'peak_time': self.get_peak_time()
        }
    
    def reset(self):
        self._start_time = time.time()
        self._total_danmaku_count = 0
        self._danmaku_history.clear()
        self._minute_stats.clear()
        self._word_frequency.clear()
        self._character_usage.clear()
        self._scene_distribution.clear()
        self._current_minute_count = 0
        self._current_minute_start = time.time()

stats_manager = StatsManager()

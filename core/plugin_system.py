from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Callable
import importlib
import os

class BaseGameAdapter(ABC):
    """游戏适配器基类"""
    
    @abstractmethod
    def get_name(self) -> str:
        """返回适配器名称"""
        pass
    
    @abstractmethod
    def get_supported_games(self) -> List[str]:
        """返回支持的游戏列表"""
        pass
    
    @abstractmethod
    def preprocess_image(self, image) -> Any:
        """预处理图像，返回适合该游戏的处理结果"""
        pass
    
    @abstractmethod
    def extract_game_state(self, processed_image: Any) -> Dict[str, Any]:
        """提取游戏状态信息"""
        pass
    
    def get_context_prompt(self, game_state: Dict[str, Any]) -> str:
        """根据游戏状态生成AI提示词上下文"""
        return str(game_state)
    
    def get_custom_danmaku_triggers(self) -> Dict[str, Callable]:
        """返回自定义弹幕触发器"""
        return {}

class GenericGameAdapter(BaseGameAdapter):
    """通用游戏适配器"""
    
    def get_name(self) -> str:
        return "Generic"
    
    def get_supported_games(self) -> List[str]:
        return ["通用", "所有游戏"]
    
    def preprocess_image(self, image):
        return image
    
    def extract_game_state(self, processed_image: Any) -> Dict[str, Any]:
        return {
            "type": "generic",
            "action": "unknown"
        }

class PluginManager:
    _instance = None
    _adapters: Dict[str, BaseGameAdapter] = {}
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._adapters:
            self._load_builtin_adapters()
            self._plugins_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'plugins')
    
    def _load_builtin_adapters(self):
        self.register_adapter(GenericGameAdapter())
    
    def register_adapter(self, adapter: BaseGameAdapter):
        self._adapters[adapter.get_name()] = adapter
    
    def load_plugin(self, plugin_path: str) -> bool:
        try:
            spec = importlib.util.spec_from_file_location("plugin", plugin_path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            
            if hasattr(module, 'create_adapter'):
                adapter = module.create_adapter()
                if isinstance(adapter, BaseGameAdapter):
                    self.register_adapter(adapter)
                    return True
            
            return False
        except Exception as e:
            print(f"加载插件失败: {e}")
            return False
    
    def get_adapter(self, name: str) -> Optional[BaseGameAdapter]:
        return self._adapters.get(name)
    
    def get_all_adapters(self) -> Dict[str, BaseGameAdapter]:
        return self._adapters.copy()
    
    def get_available_adapters(self) -> List[str]:
        return list(self._adapters.keys())
    
    def scan_plugins(self):
        if not os.path.exists(self._plugins_dir):
            return
        
        for filename in os.listdir(self._plugins_dir):
            if filename.endswith('.py') and not filename.startswith('_'):
                plugin_path = os.path.join(self._plugins_dir, filename)
                self.load_plugin(plugin_path)

plugin_manager = PluginManager()

from core.config_manager import config
import importlib.util

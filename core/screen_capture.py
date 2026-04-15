import time
import base64
import threading
from typing import Optional, Tuple, Callable
from PIL import ImageGrab
import numpy as np
import cv2

class ScreenCapture:
    def __init__(self, region=None, quality=85):
        self.region = region
        self.quality = quality
        self._running = False
        self._capture_thread = None
        self._last_frame = None
        self._callbacks = []
        self._lock = threading.Lock()
    
    def set_region(self, region):
        self.region = region
    
    def capture_screen(self):
        try:
            screenshot = ImageGrab.grab(bbox=self.region)
            frame = np.array(screenshot)
            frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            
            with self._lock:
                self._last_frame = frame
            
            return frame
        except Exception as e:
            print(f"屏幕捕获错误: {e}")
            return None
    
    def capture_to_base64(self):
        frame = self.capture_screen()
        if frame is not None:
            _, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, self.quality])
            return base64.b64encode(buffer).decode('utf-8')
        return None
    
    def start_continuous_capture(self, interval=1.0, callback=None):
        if self._running:
            return
        
        self._running = True
        if callback:
            self._callbacks.append(callback)
        
        def capture_loop():
            while self._running:
                frame = self.capture_screen()
                if frame is not None and callback:
                    try:
                        callback(frame)
                    except Exception as e:
                        print(f"回调执行错误: {e}")
                time.sleep(interval)
        
        self._capture_thread = threading.Thread(target=capture_loop, daemon=True)
        self._capture_thread.start()
    
    def stop_continuous_capture(self):
        self._running = False
        if self._capture_thread:
            self._capture_thread.join(timeout=2.0)
            self._capture_thread = None
    
    def get_last_frame(self):
        with self._lock:
            return self._last_frame
    
    def register_callback(self, callback):
        self._callbacks.append(callback)
    
    @staticmethod
    def get_screen_size():
        from PIL import ImageGrab
        screenshot = ImageGrab.grab()
        return screenshot.size

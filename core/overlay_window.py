from typing import List
from PySide6.QtCore import Qt, QTimer, QPoint, QRect
from PySide6.QtGui import QPainter, QColor, QFont, QPen, QBrush, QLinearGradient, QImage
from PySide6.QtWidgets import QWidget, QApplication

class OverlayWindow(QWidget):
    def __init__(self):
        super().__init__()
        
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint | 
            Qt.WindowType.WindowStaysOnTopHint | 
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        
        # 启用双缓冲以消除闪烁
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.setAutoFillBackground(False)
        
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)
        
        self.danmaku_items = []
        self._opacity = 0.9
        
        # 高性能定时器 - 60FPS (约16.67ms)
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)  # 高精度定时器
        self._timer.timeout.connect(self.update_danmaku)
        self._timer.start(16)  # ~60 FPS
        
        self._last_update_time = 0
        self._frame_count = 0
        
        self._mouse_pressed = False
        self._drag_position = QPoint()
    
    def set_opacity(self, opacity: float):
        self._opacity = max(0.1, min(1.0, opacity))
        self.setWindowOpacity(self._opacity)
    
    def update_danmaku_items(self, items):
        if items:
            self.danmaku_items.extend(items)
            self.update()  # 立即刷新
    
    def clear_danmaku(self):
        self.danmaku_items.clear()
        self.update()
    
    def update_danmaku(self):
        from time import time, perf_counter
        current_time = perf_counter()  # 使用更高精度的时间
        dt = current_time - self._last_update_time if self._last_update_time > 0 else 0.016
        self._last_update_time = current_time
        
        needs_update = False
        for item in self.danmaku_items:
            if hasattr(item, 'is_alive') and item.is_alive:
                item.x -= item.speed * dt
                
                text_width = len(item.text) * item.font_size * 0.6
                if item.x < -text_width:
                    item.is_alive = True
                    needs_update = True
        
        if needs_update:
            self.danmaku_items = [d for d in self.danmaku_items if d.is_alive]
            self.update()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        
        # 启用抗锯齿和文本抗锯齿
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        
        # 设置合成模式为源覆盖（提高透明度渲染性能）
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        
        # 清除背景（保持透明）
        painter.fillRect(self.rect(), Qt.GlobalColor.transparent)
        
        # 批量绘制所有弹幕
        for item in self.danmaku_items:
            if not hasattr(item, 'is_alive') or not item.is_alive:
                continue
            
            color = QColor(item.color)
            
            x_pos = int(item.x)
            y_pos = int(item.y)
            
            # 设置字体（只设置一次）
            font = QFont("Microsoft YaHei", item.font_size, QFont.Weight.Bold)
            painter.setFont(font)
            
            # 绘制白色描边（提升可读性）
            outline_color = QColor(255, 255, 255, 180)
            outline_pen = QPen(outline_color)
            outline_pen.setWidthF(2.5)
            painter.setPen(outline_pen)
            painter.drawText(QPoint(x_pos + 1, y_pos + 1), item.text)
            
            # 绘制主文字（带渐变效果）
            main_pen = QPen(color)
            main_pen.setWidthF(1.5)
            painter.setPen(main_pen)
            painter.drawText(QPoint(x_pos, y_pos), item.text)
        
        painter.end()
    
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._mouse_pressed = True
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
    
    def mouseMoveEvent(self, event):
        if self._mouse_pressed and (event.buttons() & Qt.MouseButton.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_position)
    
    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._mouse_pressed = False
    
    def show_overlay(self):
        self.show()
        self.activateWindow()
        self.raise_()
    
    def hide_overlay(self):
        self.hide()

class OverlayManager:
    _instance = None
    _initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not self._initialized:
            self._initialized = True
            self.overlay = None
    
    def get_overlay(self) -> OverlayWindow:
        if self.overlay is None:
            self.overlay = OverlayWindow()
        return self.overlay
    
    def show(self):
        overlay = self.get_overlay()
        overlay.show_overlay()
    
    def hide(self):
        if self.overlay:
            self.overlay.hide_overlay()
    
    def is_visible(self) -> bool:
        return self.overlay is not None and self.overlay.isVisible()

overlay_manager = OverlayManager()

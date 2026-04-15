import sys
import time
import threading
from typing import Optional
from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QPushButton, QLabel, QTextEdit, QComboBox, 
                            QLineEdit, QGroupBox, QSpinBox, QDoubleSpinBox,
                            QSlider, QTabWidget, QGridLayout, QFrame, 
                            QScrollArea, QSplitter, QProgressBar, QCheckBox,
                            QMessageBox, QApplication)
from PySide6.QtCore import Qt, QTimer, Signal, QObject, QThread
from PySide6.QtGui import QFont, QColor, QIcon

from core.screen_capture import ScreenCapture
from core.ai_service import QwenAI
from core.danmaku_engine import DanmakuEngine
from core.overlay_window import overlay_manager
from core.character_system import character_manager
from core.stats_manager import stats_manager
from core.config_manager import config

class AIThread(QThread):
    danmaku_ready = Signal(list)
    status_update = Signal(str)
    
    def __init__(self):
        super().__init__()
        self._running = False
        self._ai = QwenAI()
        self._screen = ScreenCapture()
        self._engine = DanmakuEngine()
        self._lock = threading.Lock()
        
        screen_size = ScreenCapture.get_screen_size()
        self._engine.set_screen_size(*screen_size)
    
    def run(self):
        self._running = True
        
        while self._running:
            try:
                image_base64 = self._screen.capture_to_base64()
                
                if image_base64:
                    character = character_manager.get_current_character()
                    char_config = character.to_dict() if character else None
                    
                    comment = self._ai.analyze_gameplay(
                        image_base64,
                        character_personality=char_config
                    )
                    
                    if comment:
                        batch_count = self._engine.get_batch_count()
                        texts = [comment] + [comment] * (batch_count - 1) if batch_count > 1 else [comment]
                        
                        new_items = self._engine.generate_danmaku(texts)
                        
                        if new_items:
                            for item in new_items:
                                stats_manager.record_danmaku(
                                    text=item.text,
                                    character_name=character.name if character else "default",
                                    speed=item.speed,
                                    font_size=item.font_size
                                )
                            
                            self.danmaku_ready.emit(new_items)
                            self.status_update.emit(f"生成弹幕: {comment}")
                        
                        interval = self._engine.get_next_interval()
                        time.sleep(interval)
                    else:
                        time.sleep(2.0)
                else:
                    time.sleep(1.0)
                    
            except Exception as e:
                self.status_update.emit(f"错误: {str(e)}")
                time.sleep(2.0)
    
    def stop(self):
        self._running = False
        self.wait()

class DashboardWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self.update_stats)
        self._update_timer.start(1000)
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        title_label = QLabel("📊 数据看板")
        title_label.setFont(QFont("Microsoft YaHei", 16, QFont.Weight.Bold))
        layout.addWidget(title_label)
        
        stats_group = QGroupBox("实时统计")
        stats_layout = QGridLayout(stats_group)
        
        self.total_label = QLabel("总弹幕数: 0")
        self.rate_label = QLabel("每分钟: 0.0 条")
        self.uptime_label = QLabel("运行时间: 00:00:00")
        self.current_on_screen = QLabel("当前屏幕: 0 条")
        
        stats_layout.addWidget(self.total_label, 0, 0)
        stats_layout.addWidget(self.rate_label, 0, 1)
        stats_layout.addWidget(self.uptime_label, 1, 0)
        stats_layout.addWidget(self.current_on_screen, 1, 1)
        
        layout.addWidget(stats_group)
        
        hourly_group = QGroupBox("小时统计")
        hourly_layout = QGridLayout(hourly_group)
        
        self.hourly_total = QLabel("总计: 0")
        self.hourly_avg = QLabel("平均/分钟: 0.0")
        self.hourly_max = QLabel("峰值/分钟: 0")
        self.hourly_min = QLabel("最低/分钟: 0")
        
        hourly_layout.addWidget(self.hourly_total, 0, 0)
        hourly_layout.addWidget(self.hourly_avg, 0, 1)
        hourly_layout.addWidget(self.hourly_max, 1, 0)
        hourly_layout.addWidget(self.hourly_min, 1, 1)
        
        layout.addWidget(hourly_group)
        
        hot_words_group = QGroupBox("🔥 热词排行")
        hot_words_layout = QVBoxLayout(hot_words_group)
        
        self.hot_words_label = QLabel("暂无数据")
        self.hot_words_label.setWordWrap(True)
        hot_words_layout.addWidget(self.hot_words_label)
        
        layout.addWidget(hot_words_group)
        
        recent_group = QGroupBox("最近弹幕")
        recent_layout = QVBoxLayout(recent_group)
        
        self.recent_text = QTextEdit()
        self.recent_text.setReadOnly(True)
        self.recent_text.setMaximumHeight(150)
        recent_layout.addWidget(self.recent_text)
        
        layout.addWidget(recent_group)
        
        layout.addStretch()
    
    def update_stats(self):
        summary = stats_manager.get_summary()
        
        self.total_label.setText(f"总弹幕数: {summary['total_danmaku']}")
        self.rate_label.setText(f"每分钟: {summary['per_minute_rate']:.1f} 条")
        self.uptime_label.setText(f"运行时间: {summary['uptime']}")
        
        engine_stats = overlay_manager.get_overlay().danmaku_engine.get_stats() if hasattr(overlay_manager.get_overlay(), 'danmaku_engine') else {"current_on_screen": 0}
        self.current_on_screen.setText(f"当前屏幕: {engine_stats['current_on_screen']} 条")
        
        hourly = summary['hourly_stats']
        self.hourly_total.setText(f"总计: {hourly['total']}")
        self.hourly_avg.setText(f"平均/分钟: {hourly['avg_per_minute']:.1f}")
        self.hourly_max.setText(f"峰值/分钟: {hourly['max_per_minute']}")
        self.hourly_min.setText(f"最低/分钟: {hourly['min_per_minute']}")
        
        hot_words = summary['top_words']
        if hot_words:
            hot_words_text = "\n".join([f"{i+1}. {word} ({count})" 
                                       for i, (word, count) in enumerate(hot_words)])
            self.hot_words_label.setText(hot_words_text)
        
        recent = stats_manager.get_recent_danmaku(10)
        if recent:
            recent_texts = [f"[{d['text']}]" for d in recent[::-1]]
            self.recent_text.setText("\n".join(recent_texts))

class SettingsWidget(QWidget):
    settings_changed = Signal()
    
    def __init__(self):
        super().__init__()
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        content_layout = QVBoxLayout(content)
        
        ai_group = QGroupBox("🤖 AI 设置")
        ai_layout = QGridLayout(ai_group)
        
        ai_layout.addWidget(QLabel("API Key:"), 0, 0)
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setText(config.get('ai.api_key', ''))
        self.api_key_edit.textChanged.connect(self.on_api_key_changed)
        ai_layout.addWidget(self.api_key_edit, 0, 1)
        
        ai_layout.addWidget(QLabel("模型:"), 1, 0)
        self.model_combo = QComboBox()
        self.model_combo.addItems([
            "qwen3.5-omni-plus",
            "qwen-vl-max",
            "qwen-vl-plus",
            "gpt-4o",
            "claude-3-opus"
        ])
        self.model_combo.setCurrentText(config.get('ai.model', 'qwen3.5-omni-plus'))
        self.model_combo.currentTextChanged.connect(self.on_model_changed)
        ai_layout.addWidget(self.model_combo, 1, 1)
        
        ai_layout.addWidget(QLabel("温度 (创造性):"), 2, 0)
        self.temp_slider = QSlider(Qt.Orientation.Horizontal)
        self.temp_slider.setRange(0, 100)
        self.temp_slider.setValue(int(config.get('ai.temperature', 0.8) * 100))
        self.temp_slider.valueChanged.connect(self.on_temperature_changed)
        ai_layout.addWidget(self.temp_slider, 2, 1)
        
        self.test_btn = QPushButton("🧪 测试连接")
        self.test_btn.clicked.connect(self.test_connection)
        ai_layout.addWidget(self.test_btn, 3, 0, 1, 2)
        
        self.test_result = QLabel("")
        self.test_result.setWordWrap(True)
        ai_layout.addWidget(self.test_result, 4, 0, 1, 2)
        
        content_layout.addWidget(ai_group)
        
        danmaku_group = QGroupBox("💬 弹幕设置")
        danmaku_layout = QGridLayout(danmaku_group)
        
        danmaku_layout.addWidget(QLabel("最大同屏数量:"), 0, 0)
        self.max_on_screen_spin = QSpinBox()
        self.max_on_screen_spin.setRange(10, 200)
        self.max_on_screen_spin.setValue(config.get('danmaku.max_on_screen', 50))
        self.max_on_screen_spin.valueChanged.connect(self.on_danmaku_setting_changed)
        danmaku_layout.addWidget(self.max_on_screen_spin, 0, 1)
        
        danmaku_layout.addWidget(QLabel("速度范围 (最小):"), 1, 0)
        self.speed_min_spin = QSpinBox()
        self.speed_min_spin.setRange(50, 500)
        self.speed_min_spin.setValue(config.get('danmaku.speed_range', [100, 300])[0])
        self.speed_min_spin.valueChanged.connect(self.on_danmaku_setting_changed)
        danmaku_layout.addWidget(self.speed_min_spin, 1, 1)
        
        danmaku_layout.addWidget(QLabel("速度范围 (最大):"), 2, 0)
        self.speed_max_spin = QSpinBox()
        self.speed_max_spin.setRange(50, 500)
        self.speed_max_spin.setValue(config.get('danmaku.speed_range', [100, 300])[1])
        self.speed_max_spin.valueChanged.connect(self.on_danmaku_setting_changed)
        danmaku_layout.addWidget(self.speed_max_spin, 2, 1)
        
        danmaku_layout.addWidget(QLabel("字号范围 (最小):"), 3, 0)
        self.font_min_spin = QSpinBox()
        self.font_min_spin.setRange(12, 40)
        self.font_min_spin.setValue(config.get('danmaku.font_size_range', [16, 28])[0])
        self.font_min_spin.valueChanged.connect(self.on_danmaku_setting_changed)
        danmaku_layout.addWidget(self.font_min_spin, 3, 1)
        
        danmaku_layout.addWidget(QLabel("字号范围 (最大):"), 4, 0)
        self.font_max_spin = QSpinBox()
        self.font_max_spin.setRange(12, 40)
        self.font_max_spin.setValue(config.get('danmaku.font_size_range', [16, 28])[1])
        self.font_max_spin.valueChanged.connect(self.on_danmaku_setting_changed)
        danmaku_layout.addWidget(self.font_max_spin, 4, 1)
        
        content_layout.addWidget(danmaku_group)
        
        character_group = QGroupBox("🎭 角色人格")
        character_layout = QGridLayout(character_group)
        
        character_layout.addWidget(QLabel("选择角色:"), 0, 0)
        self.character_combo = QComboBox()
        self.refresh_characters()
        self.character_combo.currentTextChanged.connect(self.on_character_changed)
        character_layout.addWidget(self.character_combo, 0, 1)
        
        content_layout.addWidget(character_group)
        
        content_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)
    
    def refresh_characters(self):
        self.character_combo.clear()
        characters = character_manager.get_character_names()
        self.character_combo.addItems(characters)
        current = config.get('character.current', 'default')
        index = self.character_combo.findText(current)
        if index >= 0:
            self.character_combo.setCurrentIndex(index)
    
    def on_api_key_changed(self, text):
        config.set('ai.api_key', text)
        self.settings_changed.emit()
    
    def on_model_changed(self, text):
        config.set('ai.model', text)
        self.settings_changed.emit()
    
    def on_temperature_changed(self, value):
        temp = value / 100.0
        config.set('ai.temperature', temp)
        self.settings_changed.emit()
    
    def on_danmaku_setting_changed(self):
        config.set('danmaku.max_on_screen', self.max_on_screen_spin.value())
        config.set('danmaku.speed_range', [self.speed_min_spin.value(), self.speed_max_spin.value()])
        config.set('danmaku.font_size_range', [self.font_min_spin.value(), self.font_max_spin.value()])
        self.settings_changed.emit()
    
    def on_character_changed(self, name):
        character_manager.set_current_character(name)
        self.settings_changed.emit()
    
    def test_connection(self):
        self.test_result.setText("测试中...")
        self.test_result.setStyleSheet("color: blue;")
        
        api_key = self.api_key_edit.text()
        model = self.model_combo.currentText()
        
        ai = QwenAI()
        ai.set_api_key(api_key)
        ai.set_model(model)
        
        result = ai.test_connection()
        
        if result['success']:
            self.test_result.setText(f"✅ {result['message']}: {result['response']}")
            self.test_result.setStyleSheet("color: green;")
        else:
            self.test_result.setText(f"❌ {result['message']}\n{result.get('error', '')}")
            self.test_result.setStyleSheet("color: red;")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🎮 AI弹幕评论游戏系统 v1.0")
        self.setGeometry(100, 100, 1200, 800)
        
        self._ai_thread = None
        self._is_running = False
        
        self.init_ui()
        self.apply_styles()
    
    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        header_layout = QHBoxLayout()
        
        title_label = QLabel("🎮 AI弹幕评论游戏系统")
        title_label.setFont(QFont("Microsoft YaHei", 20, QFont.Weight.Bold))
        header_layout.addWidget(title_label)
        
        header_layout.addStretch()
        
        self.start_btn = QPushButton("▶️ 开始")
        self.start_btn.setMinimumSize(120, 40)
        self.start_btn.clicked.connect(self.toggle_start_stop)
        header_layout.addWidget(self.start_btn)
        
        self.overlay_btn = QPushButton("📺 显示Overlay")
        self.overlay_btn.setMinimumSize(140, 40)
        self.overlay_btn.setCheckable(True)
        self.overlay_btn.clicked.connect(self.toggle_overlay)
        header_layout.addWidget(self.overlay_btn)
        
        main_layout.addLayout(header_layout)
        
        status_bar = QHBoxLayout()
        self.status_label = QLabel("状态: 就绪")
        status_bar.addWidget(self.status_label)
        
        status_bar.addStretch()
        
        self.fps_label = QLabel("FPS: --")
        status_bar.addWidget(self.fps_label)
        
        main_layout.addLayout(status_bar)
        
        tabs = QTabWidget()
        
        self.dashboard = DashboardWidget()
        tabs.addTab(self.dashboard, "📊 数据看板")
        
        self.settings = SettingsWidget()
        tabs.addTab(self.settings, "⚙️ 设置")
        
        log_group = QGroupBox("📝 日志")
        log_layout = QVBoxLayout(log_group)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        
        tabs.addTab(log_group, "📋 日志")
        
        main_layout.addWidget(tabs)
        
        footer_layout = QHBoxLayout()
        
        self.test_danmaku_btn = QPushButton("🎯 测试弹幕")
        self.test_danmaku_btn.clicked.connect(self.test_danmaku)
        footer_layout.addWidget(self.test_danmaku_btn)
        
        self.clear_btn = QPushButton("🗑️ 清除弹幕")
        self.clear_btn.clicked.connect(self.clear_danmaku)
        footer_layout.addWidget(self.clear_btn)
        
        self.reset_stats_btn = QPushButton("🔄 重置统计")
        self.reset_stats_btn.clicked.connect(self.reset_stats)
        footer_layout.addWidget(self.reset_stats_btn)
        
        footer_layout.addStretch()
        
        version_label = QLabel("v1.0 | Powered by 阿里千问 AI")
        version_label.setStyleSheet("color: #666; font-size: 11px;")
        footer_layout.addWidget(version_label)
        
        main_layout.addLayout(footer_layout)
    
    def apply_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QLabel {
                font-size: 13px;
            }
            QPushButton {
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #4a9eff;
                color: white;
            }
            QPushButton:checked {
                background-color: #28a745;
                color: white;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QTabWidget::pane {
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QTabBar::tab {
                padding: 8px 20px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #4a9eff;
            }
            QTextEdit {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 5px;
            }
            QLineEdit {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QComboBox {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QSpinBox {
                padding: 4px;
                border: 1px solid #ddd;
                border-radius: 4px;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #ddd;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                width: 18px;
                margin: -6px 0;
                background: #4a9eff;
                border-radius: 9px;
            }
        """)
    
    def toggle_start_stop(self):
        if not self._is_running:
            self.start_ai()
        else:
            self.stop_ai()
    
    def start_ai(self):
        if not config.get('ai.api_key'):
            QMessageBox.warning(self, "警告", "请先在设置中配置AI API Key！")
            return
        
        self.log_message("启动AI弹幕系统...")
        self.status_label.setText("状态: 运行中...")
        self.status_label.setStyleSheet("color: green; font-weight: bold;")
        self.start_btn.setText("⏹️ 停止")
        self.start_btn.setStyleSheet("background-color: #dc3545; color: white;")
        
        self._ai_thread = AIThread()
        self._ai_thread.danmaku_ready.connect(self.on_danmaku_ready)
        self._ai_thread.status_update.connect(self.on_status_update)
        self._ai_thread.start()
        
        self._is_running = True
    
    def stop_ai(self):
        self.log_message("停止AI弹幕系统...")
        self.status_label.setText("状态: 已停止")
        self.status_label.setStyleSheet("color: #666; font-weight: bold;")
        self.start_btn.setText("▶️ 开始")
        self.start_btn.setStyleSheet("")
        
        if self._ai_thread:
            self._ai_thread.stop()
            self._ai_thread = None
        
        self._is_running = False
    
    def toggle_overlay(self, checked):
        if checked:
            overlay_manager.show()
            self.log_message("显示Overlay窗口")
        else:
            overlay_manager.hide()
            self.log_message("隐藏Overlay窗口")
    
    def on_danmaku_ready(self, items):
        overlay = overlay_manager.get_overlay()
        overlay.update_danmaku_items(items)
    
    def on_status_update(self, message):
        self.log_message(message)
        self.status_label.setText(f"状态: {message[:30]}...")
    
    def clear_danmaku(self):
        overlay_manager.get_overlay().clear_danmaku()
        self.log_message("已清除所有弹幕")
    
    def test_danmaku(self):
        from core.danmaku_engine import DanmakuEngine
        import random
        
        test_texts = [
            "帅！这波操作666 🔥",
            "拉完了 😂",
            "神之一手！⭐",
            "菜，这都能失误？",
            "太强了吧！💪",
            "这波啊，这波是绝杀！",
            "牛逼！！✨",
            "就这？？？🤡"
        ]
        
        engine = DanmakuEngine()
        screen_size = ScreenCapture.get_screen_size()
        engine.set_screen_size(*screen_size)
        
        selected_texts = random.sample(test_texts, min(5, len(test_texts)))
        test_items = engine.generate_danmaku(selected_texts)
        
        if test_items:
            overlay = overlay_manager.get_overlay()
            overlay.update_danmaku_items(test_items)
            
            if not self.overlay_btn.isChecked():
                self.overlay_btn.setChecked(True)
                overlay_manager.show()
            
            for item in test_items:
                stats_manager.record_danmaku(
                    text=item.text,
                    character_name="test",
                    speed=item.speed,
                    font_size=item.font_size
                )
            
            self.log_message(f"测试弹幕已发送：{len(test_items)}条")
        else:
            self.log_message("测试弹幕生成失败")
    
    def reset_stats(self):
        reply = QMessageBox.question(
            self, '确认重置',
            '确定要重置所有统计数据吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            stats_manager.reset()
            self.log_message("已重置统计数据")
    
    def log_message(self, message: str):
        timestamp = time.strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        self.log_text.append(log_entry)
    
    def closeEvent(self, event):
        if self._is_running:
            self.stop_ai()
        
        if overlay_manager.is_visible():
            overlay_manager.hide()
        
        event.accept()

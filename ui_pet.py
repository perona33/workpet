import json, os
from datetime import datetime, timedelta  # ✅ 修正：补上了 timedelta
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from config import DATA_FILE
from utils import resource_path, calculate_net_seconds
from ui_history import HistoryWindow

class WorkPet(QWidget):
    def __init__(self):
        super().__init__()
        self.start_time = None
        self.end_time = None
        self.is_working = False
        self.manual_deduct = 0
        self.month_avg_text = "猫罐头加载中🐟" 

        # Mac 适配
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(280, 240) 

        self.load_data()
        self.init_ui()
        
        # ✅ 优化：绑定 self，防止内存泄漏
        self.timer = QTimer(self) 
        self.timer.timeout.connect(self.update_display)
        self.timer.start(1000)
        
        # 🖱️ 交互变量
        self.drag_pos = None
        self.is_dragging = False
        self.lift_offset = 20    

        # 初始化回弹动画
        self.drop_animation = QPropertyAnimation(self, b"pos")
        self.drop_animation.setDuration(500) 
        self.drop_animation.setEasingCurve(QEasingCurve.OutBounce) 

    def init_ui(self):
        self.layout = QVBoxLayout()
        self.layout.setContentsMargins(20, 40, 20, 20) 
        self.setLayout(self.layout)

        self.status_label = QLabel(" UwU ")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setFont(QFont("Arial", 28, QFont.Bold))
        self.layout.addWidget(self.status_label)

        self.info_label = QLabel("工时: 00:00")
        self.info_label.setAlignment(Qt.AlignCenter)
        self.info_label.setFont(QFont("Arial", 15, QFont.Bold))
        self.info_label.setStyleSheet("color: #636e72;")
        self.layout.addWidget(self.info_label)

        self.tip_label = QLabel(self.month_avg_text)
        self.tip_label.setAlignment(Qt.AlignCenter)
        self.tip_label.setStyleSheet("color: #b2bec3;")
        self.layout.addWidget(self.tip_label)

        btn_layout = QHBoxLayout()
        self.btn_start = QPushButton("上班")
        self.btn_end = QPushButton("下班")
        
        style = """
            QPushButton { background-color: #6c5ce7; color: white; border-radius: 12px; padding: 6px 15px; font-weight: bold; }
            QPushButton:hover { background-color: #a29bfe; }
            QPushButton:disabled { background-color: #dfe6e9; color: #b2bec3; }
        """
        self.btn_start.setStyleSheet(style)
        self.btn_end.setStyleSheet(style)
        self.btn_start.clicked.connect(self.start_work)
        self.btn_end.clicked.connect(self.end_work)
        
        btn_layout.addWidget(self.btn_start)
        btn_layout.addWidget(self.btn_end)
        self.layout.addLayout(btn_layout)
        self.refresh_buttons()

    def calculate_net_duration(self, now):
        """ ✅ 优化：调用 utils 统一算法 """
        if not self.start_time:
            return timedelta(0)

        # 1. 确定计算的起点
        # 如果 start_time 是昨天，那我们就从今天的 00:00:00 开始算
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # 取 start_time 和 今天凌晨 中的较大值
        # 这样即使你昨天没下班，今天显示的也只是从 00:00 到现在的时长
        actual_start = max(self.start_time, today_start)

        # 2. 确定计算的终点
        if self.is_working:
            end = now
        else:
            # 如果下班时间是昨天的，那今天显示的战绩就是 0
            if self.end_time and self.end_time < today_start:
                return timedelta(0)
            end = self.end_time or now
            
        # 3. 调用工具类计算
        seconds = calculate_net_seconds(actual_start, end, self.manual_deduct)

        return timedelta(seconds=seconds)

    def update_display(self):
        now = datetime.now()
        
        net_duration = self.calculate_net_duration(now)
        total_seconds = int(net_duration.total_seconds())
        h, r = divmod(total_seconds, 3600)
        m, _ = divmod(r, 60)
        
        self.info_label.setText(f"今日战绩: {h:02}:{m:02}")
        self.tip_label.setText(self.month_avg_text)

        if self.is_working:
            self.status_label.setText("QwQ 盯...")
            if h >= 10:
                self.tip_label.setText("🙀 还不下班？")
                self.status_label.setStyleSheet("color: #d63031;")
            elif h >= 9:
                self.tip_label.setText("✨ 达标！快润！")
                self.status_label.setStyleSheet("color: #00b894;")
            else:
                self.status_label.setStyleSheet("color: #2d3436;")
        else:
            self.status_label.setText(" =￣ω￣= 下班" if self.end_time else " UwU 待机")

    def load_data(self):
        if not os.path.exists(DATA_FILE): return
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                today_str = datetime.now().strftime("%Y-%m-%d")
                
                # A. 恢复今日状态
                if today_str in data:
                    rec = data[today_str]
                    if rec.get('start'):
                        self.start_time = datetime.fromisoformat(rec['start'])
                        self.is_working = not rec.get('end') # ✅ 优化：逻辑更严谨
                    if rec.get('end'):
                        self.end_time = datetime.fromisoformat(rec['end'])
                    self.manual_deduct = rec.get('deduct', 0)
                # 在 load_data 的 A 部分增加：
    
                if today_str not in data:
                    # 发现今天是新的一天，但内存里还有昨天的上班状态
                    if self.is_working:
                        # 自动把昨天的记录补一个 23:59:59 的下班时间（或者你认为合理的点）
                        # 然后重置状态
                        self.is_working = False
                        self.start_time = None
                        self.end_time = None
                # B. 计算本月平均 (✅ 优化：直接调用 utils)
                current_month = datetime.now().strftime("%Y-%m")
                total_sec, valid_days = 0, 0
                for d_str, record in data.items():
                    if d_str.startswith(current_month) and d_str != today_str:
                        s = datetime.fromisoformat(record['start']) if record['start'] else None
                        e = datetime.fromisoformat(record['end']) if record['end'] else None
                        if s and e:
                            total_sec += calculate_net_seconds(s, e, record.get('deduct', 0))
                            valid_days += 1
                
                if valid_days > 0:
                    ah, am = divmod((total_sec/valid_days)//60, 60)
                    self.month_avg_text = f"本月日均: {int(ah)}时{int(am)}分"
        except Exception as e: print(f"加载失败: {e}")

    def save_data(self):
        data = {}
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, 'r', encoding='utf-8') as f: data = json.load(f)
            except: pass
        
        today_str = datetime.now().strftime("%Y-%m-%d")
        data[today_str] = {
            "start": self.start_time.isoformat() if self.start_time else None,
            "end": self.end_time.isoformat() if self.end_time else None,
            "deduct": self.manual_deduct
        }
        try:
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except: pass

    def start_work(self):
        if not self.start_time: self.start_time = datetime.now()
        self.is_working = True; self.end_time = None; self.save_data(); self.refresh_buttons()

    def end_work(self):
        self.end_time = datetime.now(); self.is_working = False; self.save_data(); self.refresh_buttons()

    def refresh_buttons(self):
        self.btn_start.setEnabled(not self.is_working)
        self.btn_end.setEnabled(self.is_working)

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        stats = menu.addAction("📊 历史记录与统计")
        quit = menu.addAction("❌ 退出")
        action = menu.exec(self.mapToGlobal(event.pos()))
        if action == quit: QApplication.quit()
        elif action == stats: 
            self.history_window = HistoryWindow(self)
            self.history_window.show()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        
        image_name = resource_path("cat_drag.png" if self.is_dragging else "cat_normal.png")
        if not os.path.exists(image_name): return

        pixmap = QPixmap(image_name)
        scaled = pixmap.scaled(self.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        x = (self.width() - scaled.width()) // 2
        y = (self.height() - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)

        if self.is_dragging:
             painter.setBrush(QBrush(QColor(0, 0, 0, 30)))
             painter.setPen(Qt.NoPen)
             shadow = QRectF(self.width()*0.2, self.height()-15, self.width()*0.6, 10)
             painter.drawEllipse(shadow)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self.setCursor(QCursor(Qt.ClosedHandCursor))
            if self.drop_animation.state() == QPropertyAnimation.Running: self.drop_animation.stop()
            self.move(self.x(), self.y() - self.lift_offset)
            self.update()

    def mouseMoveEvent(self, event):
        if self.is_dragging and self.drag_pos:
            new_pos = event.globalPosition().toPoint() - self.drag_pos
            self.move(new_pos.x(), new_pos.y() - self.lift_offset)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False; self.setCursor(QCursor(Qt.ArrowCursor)); self.update()
            self.drop_animation.setStartValue(self.pos())
            self.drop_animation.setEndValue(self.pos() + QPoint(0, self.lift_offset))
            self.drop_animation.start()
   
    def closeEvent(self, event):
        self.save_data(); event.accept()
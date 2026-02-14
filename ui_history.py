import json, os
from datetime import datetime, time
from PySide6.QtWidgets import *
from PySide6.QtCore import *
from PySide6.QtGui import *
from config import DATA_FILE, STYLE_SHEET
from utils import calculate_net_seconds

class TimeDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        editor = QTimeEdit(parent)
        editor.setDisplayFormat("HH时mm分")  # 固定格式
        editor.setCalendarPopup(False)      # 不需要弹日历
        return editor

    def setEditorData(self, editor, index):
        # 将表格里的文字转回时间设置给编辑器
        text = index.model().data(index, Qt.DisplayRole)
        if "时" in text:
            # 提取数字
            nums = "".join([c for c in text if c.isdigit()])
            if len(nums) == 4:
                t = time(int(nums[:2]), int(nums[2:]))
                editor.setTime(t)
        elif text == "进行中":
            editor.setTime(datetime.now().time())

    def setModelData(self, editor, model, index):
        # 将编辑器的时间转回文字存入表格
        t = editor.time().toString("HH时mm分")
        model.setData(index, t, Qt.EditRole)

class HistoryWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("猫粮记账本 (双击数字直接修改)")
        self.resize(780, 500)
        self.setStyleSheet(STYLE_SHEET) # 确保你代码里定义了之前的 STYLE_SHEET
        self.parent_pet = parent
        self.is_loading = False 
        self.setup_ui()
        self.load_table_data()

    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        self.setLayout(layout)

        # 1. 顶部统计卡片
        stats_card = QFrame()
        stats_card.setObjectName("StatsCard")
        card_layout = QVBoxLayout(stats_card)
        title_label = QLabel("📅 本月日均工时 (除去今日)")
        title_label.setStyleSheet("color: #636e72; font-size: 12px;")
        self.avg_label = QLabel("计算中...")
        self.avg_label.setObjectName("AvgLabel")
        card_layout.addWidget(title_label)
        card_layout.addWidget(self.avg_label)
        layout.addWidget(stats_card)

        # 2. 表格区域
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["日期", "上班时间", "下班时间", "外出扣除(分)", "有效工时"])
        
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        
        # 允许编辑模式
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.SelectedClicked)
        
        # 👇👇👇 安装“时分”专用编辑器代理 👇👇👇
        self.time_delegate = TimeDelegate(self)
        self.table.setItemDelegateForColumn(1, self.time_delegate) # 上班列
        self.table.setItemDelegateForColumn(2, self.time_delegate) # 下班列
        
        # 监听改动信号
        self.table.itemChanged.connect(self.on_item_changed)
        
        # 右键删除菜单
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
        
        layout.addWidget(self.table)

        tip_label = QLabel("💡 双击数字直接改动。日期和工时是猫咪自动算的，不能改哦。")
        tip_label.setObjectName("TipLabel")
        tip_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(tip_label)

    def load_table_data(self):
        """ 从 JSON 加载数据并渲染表格 """
        if not os.path.exists(DATA_FILE): return
        
        self.is_loading = True 
        try:
            with open(DATA_FILE, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
        except: self.data = {}

        today_str = datetime.now().strftime("%Y-%m-%d")
        current_month = datetime.now().strftime("%Y-%m")
        total_seconds, valid_days = 0, 0
        
        dates = sorted(self.data.keys(), reverse=True)
        self.table.setRowCount(len(dates))

        for r, date_str in enumerate(dates):
            record = self.data[date_str]
            # 兼容旧数据的 ISO 字符串解析
            s_dt = datetime.fromisoformat(record['start']) if record['start'] else None
            e_dt = datetime.fromisoformat(record['end']) if record['end'] else None
            deduct = record.get('deduct', 0)
            
            # 0. 日期 (只读)
            date_item = QTableWidgetItem(date_str)
            date_item.setFlags(date_item.flags() & ~Qt.ItemIsEditable) 
            self.table.setItem(r, 0, date_item)

            # 1. 上班时间
            s_text = s_dt.strftime("%H时%M分") if s_dt else "--时--分"
            self.table.setItem(r, 1, QTableWidgetItem(s_text))

            # 2. 下班时间
            e_text = e_dt.strftime("%H时%M分") if e_dt else "进行中"
            self.table.setItem(r, 2, QTableWidgetItem(e_text))

            # 3. 外出扣除
            self.table.setItem(r, 3, QTableWidgetItem(str(deduct)))

            # 4. 有效工时 (只读)
            duration_str = "--"
            if s_dt and e_dt:
                net_sec = self.calculate_net_seconds(s_dt, e_dt, deduct)
                h, r_sec = divmod(net_sec, 3600)
                m, _ = divmod(r_sec, 60)
                duration_str = f"{int(h)}h {int(m)}m"
                
                # 统计不包含今天的月均
                if date_str.startswith(current_month) and date_str != today_str and net_sec > 0:
                    valid_days += 1
                    total_seconds += net_sec

            dur_item = QTableWidgetItem(duration_str)
            dur_item.setFlags(dur_item.flags() & ~Qt.ItemIsEditable)
            dur_item.setForeground(QColor("#636e72"))
            self.table.setItem(r, 4, dur_item)
        if valid_days > 0:
            avg_sec = total_seconds / valid_days
            ah, am = divmod(avg_sec // 60, 60)
            self.avg_label.setText(f"{int(ah)}小时 {int(am)}分 / 共 {valid_days} 天")
        else:
            self.avg_label.setText(getattr(self.parent_pet, 'month_avg_text', "还没赚到猫罐头"))

        self.is_loading = False 

    def on_item_changed(self, item):
        """ 单元格被编辑后的保存逻辑 """
        if self.is_loading: return
        
        row, col = item.row(), item.column()
        date_str = self.table.item(row, 0).text()
        val = item.text().strip()
        record = self.data.get(date_str)
        if not record: return

        try:
            # 修改时间
            if col == 1 or col == 2:
                nums = "".join([c for c in val if c.isdigit()])
                if len(nums) == 4:
                    hh, mm = nums[:2], nums[2:]
                    record["start" if col == 1 else "end"] = f"{date_str}T{hh}:{mm}:00"
            
            # 修改扣除
            elif col == 3:
                record["deduct"] = int(val)

            # 写入文件
            with open(DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=4, ensure_ascii=False)
            
            # 同步主界面
            if date_str == datetime.now().strftime("%Y-%m-%d") and self.parent_pet:
                self.parent_pet.load_data()
                self.parent_pet.update_display()
            
            self.load_table_data() # 刷新计算结果
        except:
            self.load_table_data() # 出错回滚

    def show_context_menu(self, pos):
        item = self.table.itemAt(pos)
        if not item: return
        menu = QMenu(self)
        del_act = menu.addAction("🗑️ 删除此记录")
        if menu.exec(self.table.mapToGlobal(pos)) == del_act:
            self.delete_record(item.row())

    def delete_record(self, row):
        date_str = self.table.item(row, 0).text()
        if QMessageBox.question(self, "确认", f"删掉 {date_str} 的记录？") == QMessageBox.Yes:
            if date_str in self.data:
                del self.data[date_str]
                with open(DATA_FILE, 'w', encoding='utf-8') as f:
                    json.dump(self.data, f, indent=4)
                self.load_table_data()
                if date_str == datetime.now().strftime("%Y-%m-%d"):
                    self.parent_pet.start_time = None
                    self.parent_pet.end_time = None
                    self.parent_pet.is_working = False
                    self.parent_pet.update_display()

    def calculate_net_seconds(self, s, e, deduct):
        """ 核心工时算法 """
        total = (e - s).total_seconds()
        # 扣午休 (12:00-13:30)
        l_s = s.replace(hour=12, minute=0, second=0)
        l_e = s.replace(hour=13, minute=30, second=0)
        overlap = max(0, (min(e, l_e) - max(s, l_s)).total_seconds())
        return max(0, int(total - overlap - (deduct * 60)))

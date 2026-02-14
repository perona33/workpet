import os
from datetime import datetime

# --- 📁 文件路径 ---
DATA_FILE = os.path.join(os.path.expanduser("~"), "work_log.json")

# --- 🎨 样式表 ---
STYLE_SHEET = """
QWidget { font-family: "Microsoft YaHei", sans-serif; }
#StatsCard { background: #ffffff; border-radius: 12px; border: 1px solid #dfe6e9; }
#AvgLabel { font-size: 24px; font-weight: bold; color: #2d3436; }
QTableWidget { border: none; gridline-color: #f1f2f6; background: #ffffff; }
QHeaderView::section { background: #f8f9fa; padding: 8px; border: none; font-weight: bold; }
QPushButton { background: #6c5ce7; color: white; border-radius: 6px; padding: 8px; }
QPushButton:hover { background: #a29bfe; }
"""
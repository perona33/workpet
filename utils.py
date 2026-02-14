import os
import sys
from datetime import datetime

def resource_path(relative_path):
    """ 处理打包后的资源路径转换 """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def calculate_net_seconds(s, e, deduct_mins):
    """ 
    计算净工时逻辑：
    Net = (End - Start) - LunchOverlap - ManualDeduct
    """
    total = (e - s).total_seconds()
    # 扣除固定的午休时间 12:00 - 13:30
    lunch_start = s.replace(hour=12, minute=0, second=0)
    lunch_end = s.replace(hour=13, minute=30, second=0)
    
    overlap_start = max(s, lunch_start)
    overlap_end = min(e, lunch_end)
    
    lunch_overlap = 0
    if overlap_start < overlap_end:
        lunch_overlap = (overlap_end - overlap_start).total_seconds()
        
    return max(0, int(total - lunch_overlap - (deduct_mins * 60)))
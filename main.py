import sys
from PySide6.QtWidgets import QApplication
from ui_pet import WorkPet

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # 设置应用级别样式
    app.setQuitOnLastWindowClosed(False)
    
    pet = WorkPet()
    pet.show()
    
    sys.exit(app.exec())
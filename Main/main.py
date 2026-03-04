import sys
from PyQt5.QtWidgets import QApplication
from .MenuWindow import MenuWindow


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MenuWindow()
    window.show()
    sys.exit(app.exec_())
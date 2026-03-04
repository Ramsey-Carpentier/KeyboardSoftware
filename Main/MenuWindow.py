
import os

from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtGui import QFont, QPixmap
from PyQt5.QtCore import Qt, QTimer, QDateTime, QLocale

from Keyboard_designer.ui.main_window import MainWindow as DesignerWindow
from Keyboard_Tester.ui.main_window import MainWindow as TesterWindow
from .HelpWindow import HelpWindow

class MenuWindow(QWidget):
    def __init__(self):
        super().__init__()

        title = QLabel("Keyboard Tool")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)
        self.setGeometry(100, 100, 900, 600)
        self.setWindowTitle("Main - Keyboard Tool 2026")

        self.setStyleSheet("""
            QWidget {
                background-color: #f4f6f8;
                font-family: Segoe UI;
            }

            QLabel#Title {
                font-size: 36px;
                font-weight: 600;
                color: #1f2933;
            }

            QLabel#Subtitle {
                font-size: 18px;
                color: #52606d;
            }

            QPushButton#PrimaryButton {
                background-color: #0033AB;
                color: white;
                border-radius: 8px;
                padding: 14px;
                font-size: 16px;
                font-weight: 600;
            }

            QPushButton#PrimaryButton:hover {
                background-color: #1d4ed8;
            }

            QPushButton#HelpButton {
                background: transparent;
                color: #2563eb;
                font-size: 16px;
                border: none;
                font-weight: bold;
            }

          

            QLabel#Footer {
                color: #9aa5b1;
                font-size: 20px;
                margin-bottom: 15px;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignTop)

        # ================= HEADER =================
        header_layout = QHBoxLayout()

        # Logo
        self.logo = QLabel()
        logo_path = os.path.join(os.path.dirname(__file__), "../images/logo.png")
        pixmap = QPixmap(logo_path)

        if not pixmap.isNull():
            self.logo.setPixmap(
                pixmap.scaled(140, 80, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        header_layout.addWidget(self.logo)
        header_layout.addStretch()

        # Date & Time
        self.datetime_label = QLabel()
        self.datetime_label.setFont(QFont("Arial", 11, QFont.Bold))
        header_layout.addWidget(self.datetime_label)

        main_layout.addLayout(header_layout)

        # Live clock
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_datetime)
        self.timer.start(1000)
        self.update_datetime()

        # ================= TITLE =================
        title = QLabel("Keyboard Tool 2026")
        title.setFont(QFont("Arial", 26, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)

        main_layout.addSpacing(30)
        main_layout.addWidget(title)

        # ================= INFO TEXT =================
        info = QLabel(
            "Design and test custom keyboard hardware with ease.\n"
            "Choose a mode to get started."
        )
        info.setObjectName("Subtitle")
        info.setAlignment(Qt.AlignCenter)
        info.setWordWrap(True)

        main_layout.addSpacing(20)
        main_layout.addWidget(info)

        # ================= BUTTONS =================
        main_layout.addSpacing(40)

        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)
        button_layout.setSpacing(40)

        self.btn_designer = QPushButton("Open Designer")
        self.btn_tester = QPushButton("Open Tester")
        self.btn_help = QPushButton("ⓘ Help")

        self.btn_designer.setObjectName("PrimaryButton")
        self.btn_tester.setObjectName("PrimaryButton")
        self.btn_help.setObjectName("HelpButton")

        self.btn_designer.setFixedSize(240, 55)
        self.btn_tester.setFixedSize(240, 55)

        help_layout = QHBoxLayout()
        help_layout.setAlignment(Qt.AlignCenter)
        help_layout.addWidget(self.btn_help)

        self.btn_designer.setCursor(Qt.PointingHandCursor)
        self.btn_tester.setCursor(Qt.PointingHandCursor)
        self.btn_help.setCursor(Qt.PointingHandCursor)

        button_layout.addWidget(self.btn_designer)
        button_layout.addWidget(self.btn_tester)

        main_layout.addLayout(button_layout)
        main_layout.addSpacing(15)
        main_layout.addLayout(help_layout)
        main_layout.addStretch()

        # Connections
        self.btn_designer.clicked.connect(self.open_designer)
        self.btn_tester.clicked.connect(self.open_tester)
        self.btn_help.clicked.connect(self.open_help)


        # ================= FOOTER TEXT =================
        footer = QLabel("Ramsey Carpentier • Fabrice Gouba • 2026")
        footer.setObjectName("Footer")
        footer.setAlignment(Qt.AlignCenter)

        main_layout.addSpacing(20)
        main_layout.addWidget(footer)



    # ================= DATE TIME =================
    def update_datetime(self):
        locale = QLocale(QLocale.English)
        current = QDateTime.currentDateTime()
        self.datetime_label.setText(
            locale.toString(current, "dddd dd MMMM yyyy  |  HH:mm:ss")
        )
    # ================= OPEN WINDOWS =================
    def open_designer(self):
        self.designer_window = DesignerWindow(self.show_menu)
        self.designer_window.show()
        self.close()

    def open_tester(self):
        self.tester_window = TesterWindow(self.show_menu)
        self.tester_window.show()
        self.close()
    
    def open_help(self):
        self.help_window = HelpWindow(self.show_menu)
        self.help_window.show()
        self.close()

    # ================= RETURN TO MENU =================
    def show_menu(self):
        self.__init__()
        self.show()

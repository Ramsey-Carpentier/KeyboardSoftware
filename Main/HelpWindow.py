
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QLabel, QPushButton, QTextEdit, QHBoxLayout)
from PyQt5.QtGui import QFont
from PyQt5.QtCore import Qt


class HelpWindow(QWidget):
    def __init__(self, return_callback):
        super().__init__()

        self.return_callback = return_callback

        self.setWindowTitle("Help - Keyboard Tool 2026")
        self.setGeometry(150, 150, 800, 600)

        self.setStyleSheet("""
            QWidget { background-color: #e6e6e6; }
            QLabel { color: #0033AB; }
            QPushButton {
                background-color: #0033AB;
                color: white;
                padding: 10px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #2f55c8; }
        """)

        layout = QVBoxLayout(self)

        title = QLabel("Keyboard Tool Help")
        title.setFont(QFont("Arial", 22, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)

        layout.addWidget(title)
        layout.addSpacing(20)

        help_text = QTextEdit()
        help_text.setReadOnly(True)
        help_text.setFont(QFont("Arial", 12))

        help_text.setText(
            "=== DESIGNER MODE ===\n\n"
            "- Create custom keyboard layouts\n"
            "- Add keys and assign row/column pins\n"
            "- Save layouts for testing\n\n"
            "=== TESTER MODE ===\n\n"
            "- Connect hardware via serial\n"
            "- Press keys to see live feedback\n"
            "- Green = Active\n"
            "- Orange = Sticky key\n"
            "- Red/Blue = Toggle states\n\n"
            "=== TWO BOARD MODE ===\n\n"
            "- Test two keyboards side by side\n"
            "- Each board shows independent input\n\n"
            "If serial is not working:\n"
            "- Check COM port\n"
            "- Check baudrate\n"
            "- Restart device\n"
        )

        layout.addWidget(help_text)
        layout.addSpacing(20)

        btn_back = QPushButton("Back to Menu")
        btn_back.clicked.connect(self.go_back)

        layout.addWidget(btn_back)

    def go_back(self):
        self.return_callback()
        self.close()


class HelpWindow(QWidget):
    def __init__(self, return_callback):
        super().__init__()

        self.return_callback = return_callback

        self.setWindowTitle("Help - Keyboard Tool 2026")
        self.setGeometry(150, 150, 900, 600)

        self.setStyleSheet("""
            QWidget {
                background-color: #f4f6f8;
                font-family: Segoe UI;
            }

            QLabel#Title {
                font-size: 30px;
                font-weight: 600;
                color: #1f2933;
            }

            QLabel#Subtitle {
                font-size: 16px;
                color: #52606d;
            }

            QTextEdit {
                background: white;
                border-radius: 10px;
                padding: 15px;
                font-size: 14px;
                border: 1px solid #d9e2ec;
            }

            QPushButton#PrimaryButton {
                background-color: #2563eb;
                color: white;
                border-radius: 8px;
                padding: 14px;
                font-size: 16px;
                font-weight: 600;
            }

            QPushButton#PrimaryButton:hover {
                background-color: #1d4ed8;
            }
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setAlignment(Qt.AlignTop)

        # ===== TITLE =====
        title = QLabel("Help & Documentation")
        title.setObjectName("Title")
        title.setAlignment(Qt.AlignCenter)

        main_layout.addSpacing(30)
        main_layout.addWidget(title)
        main_layout.addSpacing(15)

        # ===== Subtitle =====
        subtitle = QLabel("Everything you need to know about the Keyboard Tool.")
        subtitle.setObjectName("Subtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        main_layout.addWidget(subtitle)
        main_layout.addSpacing(30)

        # ===== Help Content =====
        help_text = QTextEdit()
        help_text.setReadOnly(True)

        help_text.setText(
            "=== DESIGNER MODE ===\n\n"
            "• Create custom keyboard layouts\n"
            "• Assign row and column pins\n"
            "• Save layouts for testing\n\n"
            "=== TESTER MODE ===\n\n"
            "• Connect hardware via serial\n"
            "• Live key feedback\n"
            "• Green = Active\n"
            "• Orange = Sticky key\n"
            "• Red / Blue = Toggle states\n\n"
            "=== TROUBLESHOOTING ===\n\n"
            "• Check COM port\n"
            "• Verify baudrate\n"
            "• Restart device if needed\n"
        )

        main_layout.addWidget(help_text)
        main_layout.addSpacing(25)

        # ===== Back Button Centered =====
        button_layout = QHBoxLayout()
        button_layout.setAlignment(Qt.AlignCenter)

        btn_back = QPushButton("Back to Menu")
        btn_back.setObjectName("PrimaryButton")
        btn_back.setFixedSize(240, 55)
        btn_back.setCursor(Qt.PointingHandCursor)
        btn_back.clicked.connect(self.go_back)

        button_layout.addWidget(btn_back)

        main_layout.addLayout(button_layout)
        main_layout.addStretch()

    def go_back(self):
        self.return_callback()
        self.close()
import os
import time
import serial
import threading
from serial.tools import list_ports
from pathlib import Path
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QScrollArea, QTreeWidget, QTreeWidgetItem, QLabel, QPushButton,
    QComboBox, QMessageBox, QSlider,  QLineEdit, QFileDialog, QProgressBar 
)
from PyQt5.QtGui import QColor, QFont, QPixmap, QIntValidator
from PyQt5.QtCore import Qt, QTimer, QDateTime, QLocale, pyqtSignal

from .canvas import Canvas
from ..core.shape import Shape
from ..serial.serial_worker import SerialWorker

class MainWindow(QMainWindow):
    def __init__(self, back_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.setWindowTitle("Keyboard Tester")
        self.setGeometry(100, 100, 1400, 800)
        self.pressed_shape = None
        self.last_key = None
        self.key_start_time = None
        self.sticky_time = 1  # default 1 seconde (wordt gezet via input)
        self.sticky_active = False
        self.latest_adc_value = 0
        self.temp_values = []
        self.temp_max_samples = 10
        self.adc_values = []
        self.adc_max_samples = 5
       
        self.adc_timer = QTimer()
        self.adc_timer.timeout.connect(self.update_adc_bar)
        self.adc_timer.start(1000)   # 20x per seconde

        self.release_check_timer = QTimer()
        self.release_check_timer.timeout.connect(self.check_key_timeout)
        self.release_check_timer.start(20)

       


                

        # ---- Main layout ----
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        content_layout = QHBoxLayout()

        # ---- Back to Menu knop ----
        self.btn_back_menu = QPushButton("⏎ Back to Menu")
        self.btn_back_menu.setFixedHeight(35)

        self.btn_back_menu.setStyleSheet("""QPushButton {background-color: transparent; color: #0033AB; font-weight: bold; border-radius: 5px; padding: 6px 12px; font-size: 20px;} """)
        self.btn_back_menu.setCursor(Qt.PointingHandCursor)

        self.btn_back_menu.clicked.connect(self.go_back_to_menu)
                
        # ---- Top Header ----
        header_layout = QHBoxLayout()

        # Knop
        header_layout.addSpacing(20)
        header_layout.addWidget(self.btn_back_menu)

        # Links: logo
        self.logo_label = QLabel()
        logo_path = os.path.join(os.path.dirname(__file__), "logo.png")
        pixmap = QPixmap(logo_path)

        if not pixmap.isNull():
            self.logo_label.setPixmap(
                pixmap.scaled(120, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        header_layout.addWidget(self.logo_label)

        # Midden ruimte
        header_layout.addStretch()

        # Titel
        self.title_label = QLabel("Keyboard Tester 2026")
        self.title_label.setFont(QFont("Arial", 18, QFont.Bold))
        self.title_label.setStyleSheet("color: #0033AB;")
        self.title_label.setAlignment(Qt.AlignCenter)

        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        # Datum/tijd
        header_layout.addSpacing(20)
        self.datetime_label = QLabel()
        self.datetime_label.setFont(QFont("Arial", 12, QFont.Bold))
        self.datetime_label.setStyleSheet("color: #0033AB;")
        header_layout.addWidget(self.datetime_label)

        # Toevoegen aan main layout
        main_layout.addLayout(header_layout)

        # ---- Live clock timer ----
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_datetime)
        self.timer.start(1000)  # elke seconde

        self.update_datetime()

        # ---- Canvas ----
        self.canvas = Canvas()
        self.canvas.setStyleSheet("background-color: #d0d0d0;")
        self.release_check_timer.timeout.connect(self.canvas.update_blue_keys)

        # ---- Sidebar ----
        self.sidebar = QWidget()
        self.sidebar.setFixedWidth(250)
        self.sidebar_layout = QVBoxLayout(self.sidebar)

        # ---- Right Sidebar ----
        self.right_sidebar = QWidget()
        self.right_sidebar.setFixedWidth(250)
        self.right_sidebar_layout = QVBoxLayout(self.right_sidebar)
        self.right_sidebar_layout.setAlignment(Qt.AlignTop)
        self.right_sidebar_layout.setContentsMargins(10, 30, 10, 10)

        # ---- Serial Port selection ----
        self.combo_ports = QComboBox()
        self.btn_refresh_ports = QPushButton("⟳ Refresh Ports")
        self.btn_connect = QPushButton("Connect")
        self.btn_disconnect = QPushButton("Disconnect")

        self.btn_refresh_ports.clicked.connect(self.refresh_ports)
        self.btn_connect.clicked.connect(self.connect_serial)
        self.btn_disconnect.clicked.connect(self.disconnect_serial)

        serial_label = QLabel("Serial Port:")
        serial_label.setStyleSheet("""QLabel {font-weight: bold; color: #0033AB; font-size: 14px; margin-bottom: 8px;} """)
        self.sidebar_layout.addWidget(serial_label)
        self.sidebar_layout.addWidget(self.combo_ports)
        self.sidebar_layout.addWidget(self.btn_refresh_ports)
        self.sidebar_layout.addWidget(self.btn_connect)
        self.sidebar_layout.addWidget(self.btn_disconnect)

        
        base_dir = Path(__file__).resolve().parent
        self.keyboards_folder = base_dir.parent.parent / "Keyboards"

        # ---- Keyboard Tree ----
        self.keyboard_tree = QTreeWidget()
        self.keyboard_tree.setHeaderLabel("Keyboards")
        self.keyboard_tree.setUniformRowHeights(True)
        self.keyboard_tree.setItemsExpandable(True)
        self.keyboard_tree.setAnimated(True)
        self.keyboard_tree.setIndentation(20)
        self.keyboard_tree.setRootIsDecorated(True)
        self.keyboard_tree.itemClicked.connect(self.load_keyboard_from_tree)
        self.keyboard_tree.setStyleSheet("""
            QTreeWidget { background-color: #f8f8f8; font-size: 14px; height: 50px;}
            QTreeWidget::item { height: 28px; padding-left: 5px; }
            QTreeWidget::item:selected { background-color: #334EFF; color: white; }
        """)
        self.sidebar_layout.addWidget(self.keyboard_tree)
        self.refresh_keyboard_tree()

        #----Test 2 keyboards ----
        self.btn_test_2 = QPushButton("Test 2 Boards")
        self.btn_test_2.clicked.connect(self.activate_two_board_mode)
        self.sidebar_layout.addWidget(self.btn_test_2)

        # ---- Toolbox Add Keyboard Buttons (Two Board Mode) ----
        self.btn_add_kb1 = QPushButton("Add Keyboard 1")
        self.btn_add_kb2 = QPushButton("Add Keyboard 2")

        self.btn_add_kb1.clicked.connect(lambda: self.open_keyboard_file(1))
        self.btn_add_kb2.clicked.connect(lambda: self.open_keyboard_file(2))

        self.sidebar_layout.addWidget(self.btn_add_kb1)
        self.sidebar_layout.addWidget(self.btn_add_kb2)

        # Standaard uitgeschakeld
        self.btn_add_kb1.setEnabled(False)
        self.btn_add_kb2.setEnabled(False)
        

        # ---- Scroll area for canvas ----
        self.scroll_canvas = QScrollArea()
        self.scroll_canvas.setWidgetResizable(True)
        self.scroll_canvas.setWidget(self.canvas)

        # ---- Add sidebar and canvas ----
        content_layout.addWidget(self.sidebar, stretch=0)
        content_layout.addWidget(self.scroll_canvas, stretch=1)
        content_layout.addWidget(self.right_sidebar, stretch=0)
        main_layout.addLayout(content_layout)

        # ---- Bottom bar for zoom ----
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()
        self.zoom_label = QLabel("Zoom: 100%")
        self.zoom_label.setStyleSheet("font-weight: bold; padding: 4px;")
        btn_zoom_out = QPushButton("−")
        btn_zoom_in = QPushButton("+")
        btn_zoom_out.setFixedSize(32, 32)
        btn_zoom_in.setFixedSize(32, 32)
        btn_zoom_out.clicked.connect(lambda: self.set_zoom(self.canvas.zoom_factor / 1.1))
        btn_zoom_in.clicked.connect(lambda: self.set_zoom(self.canvas.zoom_factor * 1.1))

        btn_zoom_out.setStyleSheet("""
            QPushButton {background-color: #0033AB; color: white; font-weight: bold; border-radius: 3px;}
            QPushButton:hover {background-color: #334EFF;}""")

        btn_zoom_in.setStyleSheet("""
            QPushButton {background-color: #0033AB; color: white; font-weight: bold; border-radius: 3px;}
            QPushButton:hover {background-color: #334EFF;}""")

        bottom_bar.addWidget(self.zoom_label)
        bottom_bar.addWidget(btn_zoom_out)
        bottom_bar.addWidget(btn_zoom_in)
        main_layout.addLayout(bottom_bar)

        self.setCentralWidget(main_widget)
        

        # ---- Slider (PWM 0–100) ----
        self.pwm_label = QLabel("PWM: 0")
        self.pwm_label.setStyleSheet("""QLabel {font-size: 12px; margin-bottom: 8px;} """)
        self.pwm_slider = QSlider(Qt.Horizontal)
        self.pwm_slider.setMinimum(0)
        self.pwm_slider.setMaximum(100)
        self.pwm_slider.setValue(0)
        self.sidebar_layout.addSpacing(10)
        label_pwm = QLabel("PWM Control:")
        label_pwm.setStyleSheet("""QLabel {font-weight: bold; color: #0033AB; font-size: 14px; margin-bottom: 8px;} """)
        self.right_sidebar_layout.addWidget(label_pwm)
        self.right_sidebar_layout.addWidget(self.pwm_label)
        self.right_sidebar_layout.addWidget(self.pwm_slider)
        

        self.pwm_slider.valueChanged.connect(self.on_pwm_changed)
        # ---- Test Mode dropdown ----
        self.test_combo = QComboBox()
        self.test_combo.addItems(["ATP", "ESS"])
        self.sidebar_layout.addSpacing(10)
        label_test = QLabel("Test Mode:")
        label_test.setStyleSheet("""QLabel {font-weight: bold; color: #0033AB; font-size: 14px; margin-bottom: 8px;} """)
        self.right_sidebar_layout.addWidget(label_test)
        self.right_sidebar_layout.addWidget(self.test_combo)
        self.test_combo.currentTextChanged.connect(self.update_test_mode)


        # ---- Reset Keyboard knop ----
        self.btn_reset_leds = QPushButton("Reset Keyboard")
        self.right_sidebar_layout.addWidget(self.btn_reset_leds)
        self.btn_reset_leds.clicked.connect(self.reset_leds)

        # ---- Timer input + knop ----
        self.timer_layout = QHBoxLayout()

        # Input veld
        self.timer_input = QLineEdit()
        self.timer_input.setPlaceholderText("1 - 999")
        self.timer_input.setFixedWidth(80)

        # Alleen cijfers tussen 1 en 999 toestaan
        validator = QIntValidator(1, 999)
        self.timer_input.setValidator(validator)

        # Knop
        self.btn_set_timer = QPushButton("Set Sticky Key Timer")
        self.btn_set_timer.clicked.connect(self.set_timer)

        # Toevoegen aan horizontale layout
        self.timer_layout.addWidget(self.timer_input)
        self.timer_layout.addWidget(self.btn_set_timer)

        # Toevoegen aan sidebar
        self.right_sidebar_layout.addLayout(self.timer_layout)
        self.refresh_ports()

        # ---- LED Toggle ----
        self.btn_toggle_leds = QPushButton("Toggle LEDs")
        self.btn_toggle_leds.clicked.connect(self.toggle_leds)

        self.right_sidebar_layout.addWidget(self.btn_toggle_leds)
        self.set_controls_enabled(False)


        # ---- lightsensor progressbar ----
        self.led1_bar = QProgressBar()
        self.led1_bar.setRange(0, 255) 
        self.led_label = QLabel("led diode:")
        self.led_label.setStyleSheet("""QLabel {font-weight: bold; color: #0033AB; font-size: 14px; margin-top: 10px;}""")
        self.right_sidebar_layout.addWidget(self.led_label)
        self.right_sidebar_layout.addWidget(self.led1_bar)

        # ---- Temperature Display ----
        self.temp_label_title = QLabel("Temperature:")
        self.temp_label_title.setStyleSheet("""QLabel {font-weight: bold; color: #0033AB; font-size: 14px; margin-top: 10px;}""")
        self.temp_value_label = QLabel("-- °C")
        self.temp_value_label.setStyleSheet("""QLabel {font-size: 16px; font-weight: bold; color: black; background-color: #f0f0f0; padding: 6px; border-radius: 5px;}""")
        self.right_sidebar_layout.addWidget(self.temp_label_title)
        self.right_sidebar_layout.addWidget(self.temp_value_label)

    #----------------------------------------------FUCNTIONS---------------------------------------------------------
    def open_keyboard_file(self, board_id):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            f"Select Keyboard for Board {board_id}",
            "",
            "JSON Files (*.json)"
        )

        if file_path:
            self.canvas.load_keyboard_into_board(file_path, board_id)

    def toggle_leds(self):
        for shape in self.canvas.shapes:
            if shape.shape_type == "button":
                # Als blauw → terug naar default
                if shape.color == QColor(0, 0, 255):
                    shape.color = shape.default_color if hasattr(shape, "default_color") else QColor(200, 200, 255)
                else:
                    shape.color = QColor(0, 0, 255)

        self.canvas.update()
        
            
    def activate_two_board_mode(self):
        self.reset_leds()
        # Eerst checken of we al in dual mode zitten
        if any(s.shape_type == "board_frame" for s in self.canvas.shapes):
            return  # voorkomt dubbele frames

        # Clear canvas volledig
        self.canvas.shapes.clear()
        self.canvas.overlay_keys.clear()
        self.canvas.key_array.clear()

        frame_width = 800
        gap = 120
        start_x = 150
        start_y = 150

        left_frame = Shape(
            x=start_x,
            y=start_y,
            size=frame_width,
            width_in_grids=1,
            height_in_grids=1,
            shape_type="board_frame",
            board_id=1
        )

        right_frame = Shape(
            x=start_x + frame_width + gap,
            y=start_y,
            size=frame_width,
            width_in_grids=1,
            height_in_grids=1,
            shape_type="board_frame",
            board_id=2
        )
        self.canvas.shapes.extend([left_frame, right_frame])
        self.canvas.update()

        # Enable toolbox buttons
        self.btn_add_kb1.setEnabled(True)
        self.btn_add_kb2.setEnabled(True)


    def set_controls_enabled(self, enabled: bool):
        # Serial gerelateerde controls
        self.pwm_slider.setEnabled(enabled)
        self.test_combo.setEnabled(enabled)
        self.btn_reset_leds.setEnabled(enabled)
        self.timer_input.setEnabled(enabled)
        self.btn_set_timer.setEnabled(enabled)
        self.btn_test_2.setEnabled(enabled)
        self.keyboard_tree.setEnabled(enabled)
        
        # Disconnect alleen enabled als connected
        self.btn_disconnect.setEnabled(enabled)

        # Connect alleen enabled als NIET connected
        self.btn_connect.setEnabled(not enabled)
        
  

    def update_test_mode(self, text):
        self.canvas.test_mode = text


    # ---- Zoom ----
    def set_zoom(self, value):
        self.canvas.zoom_factor = max(0.2, min(3.0, value))
        self.zoom_label.setText(f"Zoom: {int(self.canvas.zoom_factor * 100)}%")
        self.canvas.update()

    # ---- Load keyboard files into tree ----
    def refresh_keyboard_tree(self):
        self.keyboard_tree.clear()
        if not self.keyboards_folder.exists():
            return
        for model_folder in self.keyboards_folder.iterdir():
            if model_folder.is_dir():
                model_item = QTreeWidgetItem([model_folder.name])
                model_item.setData(0, Qt.UserRole, None)
                self.keyboard_tree.addTopLevelItem(model_item)
                for file in model_folder.iterdir():
                    if file.suffix.lower() == ".json":
                        file_item = QTreeWidgetItem([file.stem])
                        file_item.setData(0, Qt.UserRole, str(file))
                        model_item.addChild(file_item)
    
    def load_keyboard_from_tree(self, item, column):
        self.reset_leds()
        file_path = item.data(0, Qt.UserRole)
        if file_path:
            file_path = Path(file_path)
            if file_path.exists():
                name, error = self.canvas.load_from_file(file_path)
                if error:
                    QMessageBox.critical(self, "Invalid Keyboard", error)
                else:
                    self.setWindowTitle(f"Keyboard Designer - {name}")







    # ---- Serial ports ----
    def refresh_ports(self):
        self.combo_ports.clear()
        for p in list_ports.comports():
            self.combo_ports.addItem(p.device)

    def connect_serial(self):
        port = self.combo_ports.currentText()
        if not port:
            return

        self.worker = SerialWorker(port)

        # Connect signals
        self.worker.keyPressed.connect(self.handle_key_press)
        self.worker.keyReleased.connect(self.handle_key_release)
        self.worker.adcUpdated.connect(self.update_adc)        
        self.worker.temperatureUpdated.connect(self.update_temperature)

        self.worker.start()

        self.update_connect_button(True)
        self.set_controls_enabled(True)

    def disconnect_serial(self):
        if hasattr(self, "worker") and self.worker:
            self.worker.stop()
            self.worker = None

        self.last_key = None
        self.canvas.clear_all_overlays()
        self.canvas.update()

        self.update_connect_button(False)
        self.set_controls_enabled(False)
    
    def update_connect_button(self, connected: bool):
        if connected:
            self.btn_connect.setStyleSheet("""
                QPushButton {
                    background-color: #00AA00;  /* green */
                    color: white;
                    font-weight: bold;
                    border-radius: 3px;
                }
                QPushButton:hover {
                    background-color: #00CC00;
                }
            """)
            self.btn_connect.setText("Connected")
        else:
            self.btn_connect.setStyleSheet("""
                QPushButton {
                    background-color: #AA0000;  /* red */
                    color: white;
                    font-weight: bold;
                    border-radius: 3px;
                }
                QPushButton:hover {
                    background-color: #CC0000;
                }
            """)
            self.btn_connect.setText("Connect")


    def on_pwm_changed(self, value):
        self.pwm_label.setText(f"PWM: {value}")
        print(f"PWM waarde: {value}")
    
    def set_timer(self):
        value = self.timer_input.text()
        if value:
            self.sticky_time = int(value) 
            print(f"Sticky timer ingesteld op {self.sticky_time} seconden")
        else:
            print("Voer een geldig getal in tussen 1 en 999")

    def update_datetime(self):
        locale = QLocale(QLocale.English)
        current = QDateTime.currentDateTime()
        self.datetime_label.setText(
            locale.toString(current, "dddd dd MMMM yyyy  |  HH:mm:ss")
        )

    def go_back_to_menu(self):
        print("Back to menu clicked")
        if self.back_callback:
            self.back_callback()

        self.close()
    
    def update_adc_bar(self):
        if self.led1_bar.value() != self.latest_adc_value:
            self.led1_bar.setValue(self.latest_adc_value)
    
    def handle_key_press(self, board_id, row, col):
        self.canvas.press_key(board_id, row, col)

    def handle_key_release(self, board_id, row, col):
        self.canvas.release_key(board_id, row, col) 
    
    def check_key_timeout(self):
        self.canvas.update_blue_keys()

    def update_temperature(self, value):

        self.temp_values.append(value)

        if len(self.temp_values) > self.temp_max_samples:
            self.temp_values.pop(0)

        avg_temp = sum(self.temp_values) / len(self.temp_values)

        self.temp_value_label.setText(f"{avg_temp:.2f} °C")
    
    def update_adc(self, value):

        self.adc_values.append(value)

        if len(self.adc_values) > self.adc_max_samples:
            self.adc_values.pop(0)

        avg_adc = int(sum(self.adc_values) / len(self.adc_values))

        self.led1_bar.setValue(avg_adc)

    def reset_leds(self):

        # Reset shape kleuren (optioneel)
        for shape in self.canvas.shapes:
            if shape.shape_type == "button":
                shape.color = (
                    shape.default_color
                    if hasattr(shape, 'default_color')
                    else QColor(200, 200, 255)
                )

        # 🔹 BELANGRIJK: reset de key states
        self.canvas.key_state.clear()
        self.canvas.key_blue_time.clear()

        # Als je dit nog gebruikt
        self.canvas.key_array.clear()
        self.canvas.clear_all_overlays()

        self.canvas.update()
import sys
import os
import json
from pathlib import Path
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLineEdit, QLabel, QFrame, QPushButton, QFileDialog, QInputDialog, 
    QScrollArea, QComboBox, QDialog,QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem
)

from PyQt5.QtGui import QPixmap, QFont, QDrag, QCursor
from PyQt5.QtCore import Qt, QMimeData,QTimer, QDateTime, QLocale

from .canvas import Canvas
from ..core.constants import AVAILABLE_ROW_PINS, AVAILABLE_COL_PINS, AVAILABLE_EXTRA_PINS, AVAILABLE_ROTARY_PINS, AVAILABLE_DIGIPOT_PINS

# ---- Main Window ----
class MainWindow(QMainWindow):
    def __init__(self, back_callback=None):
        super().__init__()
        self.back_callback = back_callback
        self.setWindowTitle("Keyboard Designer")
        self.setGeometry(100,100,1400,800)

        self.name_input = QLineEdit() 
        main_widget = QWidget()
        main_layout = QVBoxLayout(main_widget)
        content_layout = QHBoxLayout()

        top_bar = QHBoxLayout()
        top_bar.addStretch()

        # ---- Back to Menu knop ----
        self.btn_back_menu = QPushButton("⏎ Back to Menu")
        self.btn_back_menu.setFixedHeight(35)

        self.btn_back_menu.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #0033AB;
                font-weight: bold;
                border-radius: 5px;
                padding: 6px 12px;
                
                font-size: 20px;
            }
        """)
        self.btn_back_menu.setCursor(Qt.PointingHandCursor)

        self.btn_back_menu.clicked.connect(self.go_back_to_menu)
                
        # ---- Top Header ----
        header_layout = QHBoxLayout()

        # Knop
        header_layout.addSpacing(20)
        header_layout.addWidget(self.btn_back_menu)

        # Links: logo
        self.logo_label = QLabel()
        base_dir = Path(__file__).resolve().parent
        logo_path = base_dir.parent.parent / "images" / "logo.png"
        pixmap = QPixmap(str(logo_path))

        if not pixmap.isNull():
            self.logo_label.setPixmap(
                pixmap.scaled(120, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )

        header_layout.addWidget(self.logo_label)

        # Midden ruimte
        header_layout.addStretch()

        # Titel
        self.title_label = QLabel("Keyboard Designer 2026")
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


        # ---- Sidebar ----
        self.library_frame = QFrame()
        self.library_frame.setFixedWidth(250)
        self.library_frame.setStyleSheet("background-color: #f0f0f0;")
        self.library_layout = QVBoxLayout(self.library_frame)
        self.library_layout.setAlignment(Qt.AlignTop)

        info_label = QLabel("TOOLBOX")
        info_label.setWordWrap(True)
        info_label.setAlignment(Qt.AlignCenter)
        info_label.setStyleSheet("""
            QLabel {
                font-weight: bold;
                color: #333;
                padding: 6px;
                font-size: 20px;
                margin-bottom: 15px;
            }
        """)
        self.library_layout.addWidget(info_label)


        info_label = QLabel("Library")
        info_label.setWordWrap(True)
        info_label.setAlignment(Qt.AlignLeft)
        info_label.setStyleSheet("""
            QLabel {
                background-color: #0033AB;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 6px;
                                 
                border: none;
            }
        """)
        self.library_layout.addWidget(info_label)

        # Grid voor de knopjes
        self.buttons_container = QWidget()
        self.buttons_grid = QGridLayout(self.buttons_container)
        self.buttons_grid.setSpacing(5)

        # ScrollArea voor de knopjes
        self.scroll = QScrollArea()
        
        self.scroll.setWidgetResizable(True)
        self.scroll.setWidget(self.buttons_container)
        self.scroll.setFixedWidth(240)
        self.scroll.setFixedHeight(200) 

        self.library_layout.addWidget(self.scroll)
        #self.library_layout.("Library")
         
        btn_draw_layout = QPushButton("Draw Rectangle")
        btn_draw_layout.setCheckable(True)
        btn_draw_layout.clicked.connect(lambda checked: self.set_draw_mode(checked, btn_draw_layout))

        btn_draw_layout.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                border-radius: 2px;
                padding: 5px;
                font-weight: bold;
                height: 30px;
                margin-top:20px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)
        self.library_layout.addWidget(btn_draw_layout)
        


        base_dir = Path(__file__).resolve().parent
        buttons_path = base_dir.parent.parent / "buttons"

        self.load_button_library(buttons_path)

       

        # ---- Canvas ----
        self.canvas = Canvas()
        self.canvas.setStyleSheet("background-color: white;")

        # Save / Load knoppen
        btn_save = QPushButton("Save Keyboard")
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                border-radius: 2px;
                padding: 5px;
                font-weight: bold;
                height: 30px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)
        btn_save.clicked.connect(self.save_keyboard)
        btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clear = QPushButton("Clear Workspace")
        btn_clear.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                border-radius: 2px;
                padding: 5px;
                font-weight: bold;
                height: 30px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)
        btn_clear.clicked.connect(self.clear_workspace)
        btn_clear.setCursor(QCursor(Qt.PointingHandCursor))
        self.library_layout.addWidget(btn_clear)
        self.library_layout.addWidget(btn_save)

        btn_pin_table = QPushButton("Pin Mapping")
        btn_pin_table.clicked.connect(self.open_pin_table)
        btn_pin_table.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                border-radius: 2px;
                padding: 5px;
                font-weight: bold;
                height: 30px;
                margin-bottom: 20px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)
        self.library_layout.addWidget(btn_pin_table)
        

        # ---- Tree view voor keyboards----
 
        base_dir = Path(__file__).resolve().parent
        self.keyboards_folder = base_dir.parent.parent / "Keyboards"
        self.keyboard_tree = QTreeWidget()
        self.keyboard_tree.setHeaderLabel("Keyboards")
        self.keyboard_tree.setUniformRowHeights(True)     
        self.keyboard_tree.setItemsExpandable(True)        
        self.keyboard_tree.setAnimated(True)               
        self.keyboard_tree.setIndentation(20)             
        self.keyboard_tree.setRootIsDecorated(True)      
        self.keyboard_tree.itemClicked.connect(self.load_keyboard_from_tree)
        self.keyboard_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #f8f8f8;
                font-size: 14px;
            }

            QTreeWidget::item {
                height: 28px;
                padding-left: 5px;
            }

            QTreeWidget::item:selected {
                background-color: #334EFF;
                color: white;
            }

            QHeaderView::section {
                background-color: #0033AB;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding-left: 6px;
                border: none;
            }
        """)

        self.library_layout.addWidget(self.keyboard_tree)
        self.library_layout.addStretch()

        self.refresh_keyboard_tree()



        self.scroll_canvas = QScrollArea()
        self.scroll_canvas.setWidgetResizable(True)
        self.scroll_canvas.setWidget(self.canvas)

        content_layout.addWidget(self.library_frame, stretch=0)
        content_layout.addWidget(self.scroll_canvas, stretch=1)

        main_layout.addLayout(content_layout)

        


        # ---- Onderbalk (zoom controls) ----
        bottom_bar = QHBoxLayout()
        bottom_bar.addStretch()

        self.zoom_label = QLabel("Zoom: 100%")
        self.zoom_label.setStyleSheet("font-weight: bold; padding: 4px;")

        btn_zoom_out = QPushButton("−")
        btn_zoom_in = QPushButton("+")

        btn_zoom_out.setFixedSize(32, 32)
        btn_zoom_in.setFixedSize(32, 32)

        btn_zoom_out.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                font-weight: bold;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)

        btn_zoom_in.setStyleSheet("""
            QPushButton {
                background-color: #0033AB;
                color: white;
                font-weight: bold;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #334EFF;
            }
        """)

        btn_zoom_out.clicked.connect(lambda: self.set_zoom(self.canvas.zoom_factor / 1.1))
        btn_zoom_in.clicked.connect(lambda: self.set_zoom(self.canvas.zoom_factor * 1.1))

        bottom_bar.addWidget(self.zoom_label)
        bottom_bar.addWidget(btn_zoom_out)
        bottom_bar.addWidget(btn_zoom_in)

        main_layout.addLayout(bottom_bar)
        self.setCentralWidget(main_widget)

    def set_draw_mode(self, enabled, button):
        self.canvas.draw_rect_mode = enabled
        if enabled:
            # Groen wanneer tekenmodus aan
            button.setStyleSheet("""
                QPushButton {
                    background-color: #28a745;  /* groen */
                    color: white;
                    border-radius: 2px;
                    padding: 5px;
                    font-weight: bold;
                    height: 30px;
                }
                QPushButton:hover {
                    background-color: #34c759;
                }
            """)
        else:
            # Terug naar standaard blauw
            button.setStyleSheet("""
                QPushButton {
                    background-color: #0033AB;
                    color: white;
                    border-radius: 2px;
                    padding: 5px;
                    font-weight: bold;
                    height: 30px;
                }
                QPushButton:hover {
                    background-color: #334EFF;
                }
            """)


    def set_zoom(self, value):
        self.canvas.zoom_factor = max(0.2, min(3.0, value))
        percent = int(self.canvas.zoom_factor * 100)
        self.zoom_label.setText(f"Zoom: {percent}%")
        self.canvas.update()


    def load_button_library(self, folder):
        folder_path = Path(folder)
        if not folder_path.exists():
            print(f"Map {folder} bestaat niet.")
            return

        row = 0
        col = 0

        for file in folder_path.iterdir():
            if file.suffix.lower() in [".png", ".jpg", ".jpeg"]:
                pixmap = QPixmap(str(file)).scaled(80,80,Qt.KeepAspectRatio,Qt.SmoothTransformation)
                btn = QLabel()
                btn.setPixmap(pixmap)
                btn.setFixedSize(90,90)
                btn.setAlignment(Qt.AlignCenter)
                btn.setFrameStyle(QFrame.StyledPanel | QFrame.Raised)
                btn.setCursor(QCursor(Qt.PointingHandCursor))
                btn.mousePressEvent = lambda e, f=file: self.start_drag(e, f)

                self.buttons_grid.addWidget(btn, row, col)

                col += 1
                if col >= 2:   # 2 naast elkaar
                    col = 0
                    row += 1


    def start_drag(self, event, file_path):
        name, ok = QInputDialog.getText(self, "Knop Naam", "Voer een naam voor de knop in:", text=self.name_input.text())
        if not ok:
            return
        mimeData = QMimeData()
        mimeData.setData("application/x-button", f"{file_path}|{name}".encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mimeData)
        drag.setPixmap(QPixmap(str(file_path)).scaled(70,70,Qt.KeepAspectRatio,Qt.SmoothTransformation))
        drag.exec_(Qt.CopyAction)

    def save_keyboard(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Opslaan keyboard", "", "JSON Files (*.json)")
        if filename:
            name, ok = QInputDialog.getText(self, "Keyboard Naam", "Geef een naam voor dit keyboard:")
            if ok:
                self.canvas.save_to_file(filename, name)
    
    def clear_workspace(self):
        reply = QInputDialog.getText(self, "Clear Workspace", 
                                    "Weet je zeker dat je alles wilt verwijderen? Type 'YES' om te bevestigen:")
        if reply[0].upper() == "YES":
            self.canvas.shapes.clear()
            self.canvas.update()
            self.refresh_keyboard_tree()

    def refresh_keyboard_tree(self):
        self.keyboard_tree.clear()

        if not self.keyboards_folder.exists():
            return

        for model_folder in self.keyboards_folder.iterdir():
            if model_folder.is_dir():
                model_item = QTreeWidgetItem([model_folder.name])
                model_item.setData(0, Qt.UserRole, None)  # map = geen bestand
                self.keyboard_tree.addTopLevelItem(model_item)

                for file in model_folder.iterdir():
                    if file.suffix.lower() == ".json":
                        file_item = QTreeWidgetItem([file.stem])
                        file_item.setData(0, Qt.UserRole, str(file))
                        model_item.addChild(file_item)

    def load_keyboard_from_tree(self, item, column):
        file_path = item.data(0, Qt.UserRole)

        # Alleen laden als het een JSON-bestand is (niet als het een map is)
        if file_path:
            file_path = Path(file_path)
            if file_path.exists():
                self.canvas.load_from_file(file_path)

    def open_pin_table(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Pin Mapping Table")
        dialog.setMinimumSize(600, 400)
        layout = QVBoxLayout(dialog)
        
        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(["Knop Naam", "Row Pin", "Column Pin", "IO Expander 3", "Rotary - CS", "Digitpot - CS"])
        table.setRowCount(len(self.canvas.shapes))
        
        for i, shape in enumerate(self.canvas.shapes):
            table.setItem(i, 0, QTableWidgetItem(shape.text))
            
            # Row Pin dropdown
            row_dropdown = QComboBox()
            row_dropdown.addItem("— geen —")
            for pin in [f"IO1R{n}" for n in range(0, 21)]:
                row_dropdown.addItem(pin)
            if shape.row_pin:
                row_dropdown.setCurrentText(shape.row_pin)
            table.setCellWidget(i, 1, row_dropdown)
            
            # Column Pin dropdown
            col_dropdown = QComboBox()
            col_dropdown.addItem("— geen —")
            for pin in [f"IO2C{n}" for n in range(0, 21)]:
                col_dropdown.addItem(pin)
            if shape.col_pin:
                col_dropdown.setCurrentText(shape.col_pin)
            table.setCellWidget(i, 2, col_dropdown)

            # IO Expander 3

            io_dropdown = QComboBox()
            io_dropdown.addItem("— geen —")
            for pin in AVAILABLE_EXTRA_PINS:
                io_dropdown.addItem(pin)

            if shape.io_expander:
                io_dropdown.setCurrentText(shape.io_expander)

            table.setCellWidget(i, 3, io_dropdown)

            # Rotary - CS
            rotary_dropdown = QComboBox()
            rotary_dropdown.addItem("— geen —")
            for pin in AVAILABLE_ROTARY_PINS:
                rotary_dropdown.addItem(pin)

            if shape.rotary:
                rotary_dropdown.setCurrentText(shape.rotary)

            table.setCellWidget(i, 4, rotary_dropdown)

            # Digitpot - CS

            digipot_dropdown = QComboBox()
            digipot_dropdown.addItem("— geen —")
            for pin in AVAILABLE_DIGIPOT_PINS:
                digipot_dropdown.addItem(pin)

            if shape.digipot:
                digipot_dropdown.setCurrentText(shape.digipot)

            table.setCellWidget(i, 5, digipot_dropdown)
        
        btn_save = QPushButton("Save Changes")
        btn_save.clicked.connect(lambda: self.save_pin_table(table, dialog))
        
        layout.addWidget(table)
        layout.addWidget(btn_save)
        dialog.exec_()

    def save_pin_table(self, table, dialog):
        for i, shape in enumerate(self.canvas.shapes):

            # Row
            row_widget = table.cellWidget(i, 1)
            shape.row_pin = (
                None if row_widget.currentText() == "— geen —"
                else row_widget.currentText()
            )

            # Column
            col_widget = table.cellWidget(i, 2)
            shape.col_pin = (
                None if col_widget.currentText() == "— geen —"
                else col_widget.currentText()
            )

            # IO Expander
            io_widget = table.cellWidget(i, 3)
            shape.io_expander = (
                None if io_widget.currentText() == "— geen —"
                else io_widget.currentText()
            )

            # Rotary
            rotary_widget = table.cellWidget(i, 4)
            shape.rotary = (
                None if rotary_widget.currentText() == "— geen —"
                else rotary_widget.currentText()
            )

            # Digitpot
            digipot_widget = table.cellWidget(i, 5)
            shape.digipot = (
                None if digipot_widget.currentText() == "— geen —"
                else digipot_widget.currentText()
            )

        self.canvas.update()
        dialog.close()

    def update_datetime(self):
        locale = QLocale(QLocale.English)
        current = QDateTime.currentDateTime()

        self.datetime_label.setText(
            locale.toString(current, "dddd dd MMMM yyyy  |  HH:mm:ss")
        )

    def go_back_to_menu(self):

        if self.back_callback:
            self.back_callback()

        self.close()

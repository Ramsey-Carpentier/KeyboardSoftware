
import json
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLineEdit, QLabel, QFrame, QPushButton, QFileDialog, QInputDialog, 
    QScrollArea, QMessageBox, QComboBox, QDialog,QTreeWidget, QTreeWidgetItem,
    QTableWidget, QTableWidgetItem, QColorDialog
)

from PyQt5.QtGui import QPainter, QColor, QFont, QPen
from PyQt5.QtCore import Qt, QRectF

from ..core.shape import Shape
from ..core.constants import GRID_SIZE, SNAP_STEP, AVAILABLE_ROW_PINS, AVAILABLE_COL_PINS, AVAILABLE_EXTRA_PINS, AVAILABLE_ROTARY_PINS, AVAILABLE_DIGIPOT_PINS


def format_button_text(text):
    parts = text.split(" ", 1)
    if len(parts) == 2:
        return parts[0] + "\n" + parts[1]
    return text

# ---- Canvas ----
class Canvas(QWidget):
    def __init__(self):
        super().__init__()
        self.shapes = []
        self.selected_shape = None
        self.offset_x = 0
        self.offset_y = 0
        self.setAcceptDrops(True)
        self.setMinimumSize(2000, 2000)  # groot voor scrollbars
        self.setFocusPolicy(Qt.StrongFocus)
        self.zoom_factor = 1.0 # <-- zoomfactor (1.0 = 100%)

        self.draw_rect_mode = False
        self.rect_start = None
        self.rect_preview = None
        self.border_thickness = 2
        self.resizing_shape = None
        self.resize_margin = 10
        self.grid_thickness = 0.5  # standaard dikte van de gridlijnen

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # raster tekenen met zoom
        step = GRID_SIZE * self.zoom_factor

        w = self.width()
        h = self.height()
        painter.setPen(QPen(Qt.lightGray, self.grid_thickness))

        x = 0
        while x < w:
            painter.drawLine(int(x), 0, int(x), h)
            x += step

        y = 0
        while y < h:
            painter.drawLine(0, int(y), w, int(y))
            y += step


        # knoppen tekenen met zoom
        for shape in self.shapes:
            size = shape.size * self.zoom_factor
            size_x = shape.size * shape.width_in_grids * self.zoom_factor
            size_y = shape.size * shape.height_in_grids * self.zoom_factor

            x = shape.x * self.zoom_factor
            y = shape.y * self.zoom_factor
            if shape.image:
                painter.drawPixmap(
                    int(x),
                    int(y),
                    int(shape.size * shape.width_in_grids * self.zoom_factor),
                    int(shape.size * shape.height_in_grids * self.zoom_factor),
                    shape.image
                )
            else:
                painter.setBrush(Qt.NoBrush)
                painter.setPen(QPen(Qt.black, shape.border_thickness))
                painter.drawRect(QRectF(x, y, size_x, size_y))
                # Resize handle tekenen
                handle_size = 8
                painter.setBrush(Qt.black)
                painter.drawRect(
                    QRectF(
                        x + size_x - handle_size,
                        y + size_y - handle_size,
                        handle_size,
                        handle_size
                    )
)

            if shape.text:
                painter.setPen(Qt.black)
                painter.setFont(QFont("Arial", int(15*self.zoom_factor), QFont.Bold))
                painter.drawText(QRectF(x, y, size_x, size_y), Qt.AlignCenter, shape.text)
            
            if ((shape.row_pin and shape.col_pin) or getattr(shape, "io_expander", None) or getattr(shape, "rotary", None) or getattr(shape, "digipot", None)):
                bol_diameter = int(12 * self.zoom_factor)
                bol_x = int(x + size_x - bol_diameter - 5)
                bol_y = int(y + size_y - bol_diameter - 5)

                painter.setBrush(Qt.green)
                painter.setPen(Qt.NoPen)
                painter.drawEllipse(bol_x, bol_y, bol_diameter, bol_diameter)

       

        # Preview rectangle tijdens tekenen
        if self.draw_rect_mode and self.rect_start and self.rect_preview:
            x1, y1 = self.rect_start
            x2, y2 = self.rect_preview

            painter.setPen(QPen(Qt.blue, 2, Qt.DashLine))
            painter.setBrush(Qt.NoBrush)

            painter.drawRect(
                QRectF(
                    x1 * self.zoom_factor,
                    y1 * self.zoom_factor,
                    (x2 - x1) * self.zoom_factor,
                    (y2 - y1) * self.zoom_factor
                )
            )


    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoom_factor *= 1.1
        else:
            self.zoom_factor /= 1.1

        self.zoom_factor = max(0.2, min(3.0, self.zoom_factor))
        self.update()

        main_window = self.window()
        if hasattr(main_window, "zoom_label"):
            percent = int(self.zoom_factor * 100)
            main_window.zoom_label.setText(f"Zoom: {percent}%")

        event.accept()


    # Selecteren van knop bij muisklik
    def mousePressEvent(self, event):
        if self.draw_rect_mode:
            self.rect_start = (
                event.x() / self.zoom_factor,
                event.y() / self.zoom_factor
            )
            self.rect_preview = self.rect_start
            return

        for shape in reversed(self.shapes):
            if shape.contains(event.x(), event.y(), self.zoom_factor):
                self.selected_shape = shape
                self.offset_x = event.x() - shape.x
                self.offset_y = event.y() - shape.y
                break
        else:
            self.selected_shape = None
        
        for shape in reversed(self.shapes):
            if self.is_on_resize_handle(shape, event.x(), event.y()):
                self.resizing_shape = shape
                return


    def mouseMoveEvent(self, event):
        if self.draw_rect_mode and self.rect_start:
            self.rect_preview = (
                event.x() / self.zoom_factor,
                event.y() / self.zoom_factor
            )
            self.update()
            return


        if self.selected_shape:
            self.selected_shape.x = event.x() - self.offset_x
            self.selected_shape.y = event.y() - self.offset_y
            self.update()
        
        if self.resizing_shape:
            shape = self.resizing_shape
            new_width = (event.x() / self.zoom_factor - shape.x)
            new_height = (event.y() / self.zoom_factor - shape.y)
            shape.width_in_grids = max(1, new_width / GRID_SIZE)
            shape.width_in_grids = max(0.5, new_width / GRID_SIZE)
            shape.height_in_grids = max(0.5, new_height / GRID_SIZE)

            self.update()
            return


    def mouseReleaseEvent(self, event):
        if self.draw_rect_mode and self.rect_start:
            x1, y1 = self.rect_start
            x2, y2 = (
                event.x() / self.zoom_factor,
                event.y() / self.zoom_factor
            )

            width = abs(x2 - x1)
            height = abs(y2 - y1)

            new_shape = Shape(
                min(x1, x2),
                min(y1, y2),
                size=GRID_SIZE,
                color=QColor(180, 220, 255),
                text="",
                width_in_grids=width / GRID_SIZE,
                height_in_grids=height / GRID_SIZE
            )
            new_shape.shape_type = "rectangle"

            new_shape.snap_to_grid()
            self.shapes.append(new_shape)

            self.rect_start = None
            self.rect_preview = None
            self.update()
            return


        if self.selected_shape:
            self.selected_shape.snap_to_grid()  # altijd in grid plaatsen
            self.update()
            self.selected_shape = None
        
        if self.resizing_shape:
            self.resizing_shape = None
            return


  

    def mouseDoubleClickEvent(self, event):
        for shape in reversed(self.shapes):
            if shape.contains(event.x(), event.y(), self.zoom_factor):

                if shape.shape_type == "button":
                    dialog = QDialog(self)
                    dialog.setFixedSize(600, 800)
                    dialog.setWindowTitle("Knop Bewerken")
                    layout = QVBoxLayout(dialog)
                    layout.setSpacing(15)          # meer ruimte tussen elementen
                    layout.setContentsMargins(30, 30, 30, 30)  # meer padding rondom

                    layout.addWidget(QLabel("Naam knop:"))
                    name_edit = QLineEdit(shape.text)
                    layout.addWidget(name_edit)
                    layout.addSpacing(20)

                    layout.addWidget(QLabel("Breedte in vakjes:"))
                    width_edit = QLineEdit(str(shape.width_in_grids))
                    layout.addWidget(width_edit)

                    layout.addWidget(QLabel("Hoogte in vakjes:"))
                    height_edit = QLineEdit(str(shape.height_in_grids))
                    layout.addWidget(height_edit)
                    layout.addSpacing(30)
                    
                    layout.addWidget(QLabel("Configuration Mode: "))
                    layout.addSpacing(10)
                                        

                    # Row dropdown
                    row_pin_dropdown = QComboBox()
                    row_pin_dropdown.addItem("— geen row —")
                    for p in AVAILABLE_ROW_PINS:
                        row_pin_dropdown.addItem(p)

                    if getattr(shape, "row_pin", None):
                        index = row_pin_dropdown.findText(shape.row_pin)
                        if index >= 0:
                            row_pin_dropdown.setCurrentIndex(index)

                    layout.addWidget(QLabel("Row:"))
                    layout.addWidget(row_pin_dropdown)

                    # Column dropdown
                    col_pin_dropdown = QComboBox()
                    col_pin_dropdown.addItem("— geen column —")
                    for p in AVAILABLE_COL_PINS:
                        col_pin_dropdown.addItem(p)

                    if getattr(shape, "col_pin", None):
                        index = col_pin_dropdown.findText(shape.col_pin)
                        if index >= 0:
                            col_pin_dropdown.setCurrentIndex(index)

                    layout.addWidget(QLabel("Column:"))
                    layout.addWidget(col_pin_dropdown)

                    # IO Expander
                    layout.addWidget(QLabel("IO Expander:"))

                    io_expander_dropdown = QComboBox()
                    io_expander_dropdown.addItem("— geen —")

                    for pin in AVAILABLE_EXTRA_PINS:
                        io_expander_dropdown.addItem(pin)

                    if getattr(shape, "io_expander", None):
                        index = io_expander_dropdown.findText(shape.io_expander)
                        if index >= 0:
                            io_expander_dropdown.setCurrentIndex(index)

                    layout.addWidget(io_expander_dropdown)

                    #rotary
                    layout.addWidget(QLabel("Rotary / CS:"))
                    
                    rotary_dropdown = QComboBox()
                    rotary_dropdown.addItem("— geen —")

                    for r in AVAILABLE_ROTARY_PINS:
                        rotary_dropdown.addItem(r)

                    if getattr(shape, "rotary", None):
                        index = rotary_dropdown.findText(shape.rotary)
                        if index >= 0:
                            rotary_dropdown.setCurrentIndex(index)

                    layout.addWidget(rotary_dropdown)

                    #Digipot
                    layout.addWidget(QLabel("Digipot / CS:"))

                   
                    digipot_dropdown = QComboBox()
                    digipot_dropdown.addItem("— geen —")

                    for r in AVAILABLE_DIGIPOT_PINS:
                        digipot_dropdown.addItem(r)

                    if getattr(shape, "digipot", None):
                        index = digipot_dropdown.findText(shape.digipot)
                        if index >= 0:
                            digipot_dropdown.setCurrentIndex(index)

                    layout.addWidget(digipot_dropdown)



                    

                    btn_layout = QHBoxLayout()
                    ok_btn = QPushButton("OK")
                    delete_btn = QPushButton("Delete")
                    cancel_btn = QPushButton("Cancel")
                    btn_layout.addWidget(ok_btn)
                    btn_layout.addWidget(delete_btn)
                    btn_layout.addWidget(cancel_btn)
                    layout.addLayout(btn_layout)
                    
                    ok_btn.clicked.connect(
                        lambda: self.update_shape(
                            shape,
                            name_edit,
                            width_edit,
                            height_edit,
                            row_pin_dropdown,
                            col_pin_dropdown,
                            io_expander_dropdown,
                            rotary_dropdown,
                            digipot_dropdown,
                            dialog
                        )
                    )

                    delete_btn.clicked.connect(lambda: self.delete_shape(shape, dialog))
                    cancel_btn.clicked.connect(dialog.close)

                    dialog.setStyleSheet("""
                        QDialog {
                            background-color: #f5f7fa;
                            min-width: 250px;
                        }

                        QLabel {
                            font-weight: bold;
                            color: #1e2a38;
                            font-size: 13px;
                            background-color: #f5f7fa;
                        }

                        QLineEdit, QComboBox {
                            padding: 6px;
                            border: 1px solid #cfd8dc;
                            border-radius: 6px;
                            background-color: white;
                        }

                        QLineEdit:focus, QComboBox:focus {
                            border: 1px solid #0033AB;
                        }

                        QPushButton {
                            background-color: #0033AB;
                            color: white;
                            border-radius: 6px;
                            padding: 6px 12px;
                            font-weight: bold;
                        }

                        QPushButton:hover {
                            background-color: #334EFF;
                        }

                        QPushButton:pressed {
                            background-color: #001f6b;
                        }
                        """)
                    
                    dialog.exec_()
                    

                elif shape.shape_type == "rectangle":
                    dialog = QDialog(self)
                    dialog.setWindowTitle("Rectangle Options")
                    layout = QVBoxLayout(dialog)

                    # Lijndikte aanpassen
                    layout.addWidget(QLabel("Lijn Dikte:"))
                    thickness_edit = QLineEdit(str(shape.border_thickness))
                    layout.addWidget(thickness_edit)

                    # Buttons voor OK, Delete, Cancel
                    btn_layout = QHBoxLayout()
                    ok_btn = QPushButton("OK")
                    delete_btn = QPushButton("Delete")
                    cancel_btn = QPushButton("Cancel")
                    btn_layout.addWidget(ok_btn)
                    btn_layout.addWidget(delete_btn)
                    btn_layout.addWidget(cancel_btn)
                    layout.addLayout(btn_layout)

                    # Functies
                    ok_btn.clicked.connect(lambda: self.update_rectangle(shape, thickness_edit, dialog))
                    delete_btn.clicked.connect(lambda: self.delete_shape(shape, dialog))
                    cancel_btn.clicked.connect(dialog.close)

                    dialog.exec_()

    def update_rectangle(self, shape, thickness_edit, dialog):
        try:
            shape.border_thickness = int(thickness_edit.text())
        except ValueError:
            pass
        self.update()
        dialog.close()
    
    def update_shape(self, shape, name_edit, width_edit, height_edit, row_dropdown, col_dropdown, io_expander_dropdown, rotary_dropdown, digipot_dropdown, dialog):
        try:
            shape.text = format_button_text(name_edit.text())
            shape.width_in_grids = float(width_edit.text())
            shape.height_in_grids = float(height_edit.text())

            # Row pin
            selected_row = row_dropdown.currentText()
            shape.row_pin = None if selected_row == "— geen row —" else selected_row

            # Column pin
            selected_col = col_dropdown.currentText()
            shape.col_pin = None if selected_col == "— geen col —" else selected_col

            # IO Expander
            selected_expander = io_expander_dropdown.currentText()
            shape.io_expander = None if selected_expander == "— geen —" else selected_expander

            # Rotary
            selected_rotary = rotary_dropdown.currentText()
            shape.rotary = None if selected_rotary == "— geen —" else selected_rotary

            # Digipot
            selected_digipot = digipot_dropdown.currentText()
            shape.digipot = None if selected_digipot == "— geen —" else selected_digipot

        except ValueError:
            pass

        # Controleer welke opties ingevuld zijn
        has_row_col = shape.row_pin and shape.col_pin
        has_io3 = shape.io_expander   # of hoe je het noemt
        has_rotary = shape.rotary     # of jouw variabele naam
        has_digipot = shape.digipot

        # Tel hoeveel systemen gekozen zijn
        selected_count = 0
        if has_row_col:
            selected_count += 1
        if has_io3:
            selected_count += 1
        if has_rotary:
            selected_count += 1
        if has_digipot:
            selected_count += 1

        # Als er meer dan 1 gekozen is → foutmelding
        if selected_count > 1:
            dialog = QDialog(self)
            dialog.setWindowTitle("Configuratie Fout")
            dialog.setFixedSize(400, 200)

            layout = QVBoxLayout(dialog)

            label = QLabel("⚠ Je mag maar één systeem kiezen.")
            label.setStyleSheet("font-size: 16px; font-weight: bold; color: red;")
            layout.addWidget(label)

            text = QLabel(
                "Kies één van:\n"
                "- Row + Column\n"
                "- IO3\n"
                "- Rotary\n"
                "- Digipot"
            )
            text.setStyleSheet("font-size: 16px; font-weight: bold; color: black;")
            layout.addWidget(text)

            btn = QPushButton("OK")
            btn.setStyleSheet("background-color: #0033AB; color: white; border-radius: 6px; padding: 6px 12px;font-weight: bold;")
            btn.clicked.connect(dialog.close)
            layout.addWidget(btn)

            dialog.exec_()
            return

        self.update()
        dialog.close()



    def delete_shape(self, shape, dialog):
        if shape in self.shapes:
            self.shapes.remove(shape)
            self.update()
        dialog.close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Delete and self.selected_shape:
            self.shapes.remove(self.selected_shape)
            self.selected_shape = None
            self.update()

    # Drag & Drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat("application/x-button"):
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event):
        data = event.mimeData().data("application/x-button")
        text = str(data, encoding="utf-8")
        filepath, name = text.split("|")
        pos = event.pos()

        # Bepaal grootte op basis van bestand
        if "3rotary.png" in filepath or "4rotary.png" in filepath or "dubbelrotary.png" in filepath or "pot.png" in filepath or "SpecialKey" in filepath:
            size = 120  # deze wordt groter
        else:
            size = 60   # standaard

        # Positie terugrekenen naar originele coördinaten
        shape = Shape(pos.x()/self.zoom_factor, pos.y()/self.zoom_factor, size=size, text=name, image_path=filepath, row_pin=None, col_pin=None)
        shape.snap_to_grid()
        self.shapes.append(shape)
        self.update()


    def save_to_file(self, filename, name):
        data = {
            "name": name,
            "shapes": [s.to_dict() for s in self.shapes]
        }
        with open(filename, "w") as f:
            json.dump(data, f, indent=4)


    def load_from_file(self, filename):
        with open(filename, "r") as f:
            data = json.load(f)
        self.shapes = [Shape.from_dict(s) for s in data.get("shapes", [])]

        self.update()
        return data.get("name", "")

        
    def is_on_resize_handle(self, shape, px, py):
        x = shape.x * self.zoom_factor
        y = shape.y * self.zoom_factor
        w = shape.size * shape.width_in_grids * self.zoom_factor
        h = shape.size * shape.height_in_grids * self.zoom_factor

        return (
            x + w - self.resize_margin <= px <= x + w and
            y + h - self.resize_margin <= py <= y + h
        )

   


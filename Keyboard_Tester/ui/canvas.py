import json
import time
from PyQt5.QtWidgets import (
    QWidget, QFileDialog 
)
from PyQt5.QtGui import QPainter, QColor, QFont, QPen
from PyQt5.QtCore import Qt, QRectF, QTimer

from ..core.shape import Shape

GRID_SIZE = 60

class Canvas(QWidget):
    def __init__(self):
        super().__init__()
        self.shapes = []
        self.pressed_shape = None
        self.setMinimumSize(2000, 2000)
        self.zoom_factor = 1.0
        self.setMouseTracking(True)
        self.test_mode = "ATP" 
        self.key_array = set() 
        self.highlight_all = False
        self.color = QColor(200, 200, 255)
        self.default_color = QColor(200, 200, 255)
        self.pin_to_shape = {}
        self.blue_button = None
        self.overlay_keys = set()
        self.sticky_active = False
        self.board_frames = []
        self.keyboard_shapes = []
        self.currently_pressed = set()
        self.btn_color = "default"
        self.active_physical_key = None 
        self.last_completed_key = None 
        self.last_key_time = 0
        self.key_state = {}
        self.key_blue_time = {}
        self.dual_mode = False

        self.blue_timer = QTimer()
        self.blue_timer.timeout.connect(self.update_blue_keys)
        self.blue_timer.start(20)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        step = GRID_SIZE * self.zoom_factor
        w, h = self.width(), self.height()
        x = 0
        while x < w:
            painter.setPen(QColor(245, 245, 245))
            painter.drawLine(int(x), 0, int(x), h)
            x += step
        y = 0
        while y < h:
            painter.setPen(QColor(245, 245, 245))
            painter.drawLine(0, int(y), w, int(y))
            y += step        
            
        for shape in self.shapes:

            x = int(shape.x * self.zoom_factor)
            y = int(shape.y * self.zoom_factor)
            w = int(shape.size * shape.width_in_grids * self.zoom_factor)
            h = int(shape.size * shape.height_in_grids * self.zoom_factor)

            # RECTANGLES
            if shape.shape_type == "rectangle":
                pen = QPen(Qt.black)
                pen.setWidth(shape.border_thickness)
                painter.setPen(pen)
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(x, y, w, h)
                continue 

            if shape.shape_type == "board_frame":
                pen = QPen(Qt.black)
                pen.setWidth(3)
                painter.setPen(Qt.NoPen)
                painter.setBrush(Qt.NoBrush) 
                painter.drawRect(x, y, w, h)
                continue
            
            
            if shape.shape_type == "add_button":
                file_path, _ = QFileDialog.getOpenFileName(
                    self,
                    "Select Keyboard JSON",
                    "",
                    "JSON Files (*.json)"
                )

                if file_path:
                    self.load_keyboard_into_board(file_path, shape.board_id)

                return
                            
            # BUTTONS
            if shape.image:
                painter.drawPixmap(x, y, w, h, shape.image)
            else:
                painter.setBrush(shape.color)
                painter.setPen(Qt.black)
                painter.drawRect(x, y, w, h)

            #Tekst
            if shape.text:
                painter.setFont(QFont("Arial", int(15 * self.zoom_factor), QFont.Bold))
                painter.setPen(QColor(0, 0, 0))
                painter.drawText(QRectF(x, y, w, h), Qt.AlignCenter, shape.text)
        
        for shape in self.shapes:
            if shape.shape_type == "board_frame":
                continue

        # ---- Key State Overlay ----
        for shape in self.shapes:

            if shape.shape_type != "button":
                continue

            row = str(shape.row_pin).strip()
            col = str(shape.col_pin).strip()

            if self.dual_mode:
                board_id = getattr(shape, "board_id", 1)
            else:
                board_id = 1

            key = (board_id, row, col)

            state = self.key_state.get(key)

            if state is None:
                continue

            x = int(shape.x * self.zoom_factor)
            y = int(shape.y * self.zoom_factor)
            w = int(shape.size * shape.width_in_grids * self.zoom_factor)
            h = int(shape.size * shape.height_in_grids * self.zoom_factor)

            if state == "green":
                
                if self.test_mode == "ATP":
                     painter.setBrush(QColor(0, 255, 0, 170))
                if self.test_mode == "ESS":
                     painter.setBrush(QColor(255, 0, 0, 170))

            elif state == "blue":

                painter.setBrush(QColor(0, 0, 255, 150))

            else:
                continue

            painter.setPen(Qt.NoPen)
            painter.drawRoundedRect(x, y, w, h, 12, 12)
                                
    def press_key(self, board_id, row, col):
        
        row = str(row).strip()
        col = str(col).strip()

        if self.dual_mode:
            key = (board_id, row, col)
        else:
            key = (1, row, col)   # force board 1
        now = time.time()
        print(key)
        # Eerste keer ooit → groen
        if key not in self.key_state:
            self.key_state[key] = "green"

        # Als hij groen is → maak blauw
        elif self.key_state[key] == "green":
            self.key_state[key] = "blue"
            self.key_blue_time[key] = now

        self.update()

    def release_key(self, board_is, row, col):
        pass 
    
    def update_blue_keys(self):

        now = time.time()

        for key in list(self.key_state.keys()):

            if self.key_state[key] == "blue":

                if now - self.key_blue_time.get(key, 0) >= 1:
                    self.key_state[key] = "green"
                    del self.key_blue_time[key]

        self.update()

    def show_green_overlay(self, row, col):
        row = str(row).strip()
        col = str(col).strip()

 
        self.overlay_keys.add((row, col))

        self.update()

    def clear_all_overlays(self):
        self.overlay_keys.clear()
        self.update()

    def update_pin_lookup(self):
        self.pin_to_shape = {}
        for shape in self.shapes:
            if shape.row_pin and shape.col_pin:
                # Convert to strings to ensure consistent matching
                key = (str(shape.row_pin).strip(), str(shape.col_pin).strip())
                self.pin_to_shape[key] = shape
                print(f"[DEBUG] Added to pin_lookup: {key}")
                
    def load_from_file(self, filename):

        with open(filename, "r") as f:
            data = json.load(f)
        shapes = [Shape.from_dict(s) for s in data.get("shapes", [])]
        self.dual_mode = False

        # Row/col pins are OPTIONAL - only required if you want serial control
        # No strict validation; allow buttons without row_pin and col_pin

        self.shapes = shapes
        for shape in self.shapes:
            if not hasattr(shape, "board_id") or shape.board_id is None:
                shape.board_id = 1
        self.update_pin_lookup()   # <-- toevoegen
        self.update()
        return data.get("name", ""), None
      

   
            
    def show_pressed_shape(self, row, col):
        row = ''.join(c for c in row if c.isprintable()).strip()
        col = ''.join(c for c in col if c.isprintable()).strip()

        for shape in self.shapes:
            if str(shape.row_pin).strip() == row and str(shape.col_pin).strip() == col:
                self.pressed_shape = shape
                break

        self.update()


    # ---- Hover ----
    def mouseMoveEvent(self, event):
        # Map event coordinates to canvas coordinates
        canvas_x = event.x() / self.zoom_factor
        canvas_y = event.y() / self.zoom_factor

        hovered = False
        for shape in self.shapes:
            if shape.image_path.lower().endswith("leds.png"):
                x1 = shape.x
                y1 = shape.y
                x2 = x1 + shape.size * shape.width_in_grids
                y2 = y1 + shape.size * shape.height_in_grids
                if x1 <= canvas_x <= x2 and y1 <= canvas_y <= y2:
                    hovered = True
                    break

        self.setCursor(Qt.PointingHandCursor if hovered else Qt.ArrowCursor)

    def mousePressEvent(self, event):
        canvas_x = event.x() / self.zoom_factor
        canvas_y = event.y() / self.zoom_factor

    

        for shape in self.shapes:
            x1 = shape.x
            y1 = shape.y
            x2 = x1 + shape.size * shape.width_in_grids
            y2 = y1 + shape.size * shape.height_in_grids

            if shape.shape_type == "add_button":

                x1 = shape.x
                y1 = shape.y
                x2 = shape.x + shape.size
                y2 = shape.y + 50

                if x1 <= canvas_x <= x2 and y1 <= canvas_y <= y2:

                    file_path, _ = QFileDialog.getOpenFileName(
                        self,
                        "Select Keyboard JSON",
                        "",
                        "JSON Files (*.json)"
                    )

                    if file_path:
                        self.load_keyboard_into_board(file_path, shape.board_id)

                    return
                

    def load_keyboard_into_board(self, file_path, board_id):

        with open(file_path, "r") as f:
            data = json.load(f)

        new_shapes = [Shape.from_dict(s) for s in data.get("shapes", [])]

        self.shapes = [
            s for s in self.shapes
            if not (s.board_id == board_id and s.shape_type == "button")
        ]

        frame = None
        for s in self.shapes:
            if s.shape_type == "board_frame" and s.board_id == board_id:
                frame = s
                break

        if not frame:
            return

        offset_x = frame.x
        offset_y = frame.y + 60
        if board_id == 2:
            self.dual_mode = True
            board1_buttons = [
                s for s in self.shapes
                if s.board_id == 1 and s.shape_type == "button"
            ]

            if board1_buttons and new_shapes:

            
                board1_top_y = min(s.y for s in board1_buttons)

               
                new_top_y = min(s.y for s in new_shapes)

               
                y_difference = board1_top_y - new_top_y

               
                offset_y = frame.y + 60 + y_difference - 330

        for s in new_shapes:
            s.x += offset_x
            s.y += offset_y
            s.board_id = board_id
            self.shapes.append(s)

        self.update()
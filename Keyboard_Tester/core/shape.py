
from pathlib import Path
from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtCore import Qt

class Shape:
    def __init__(self, x, y, size=60, color=QColor(200, 200, 255), text="", image_path="",
                 width_in_grids=1, height_in_grids=1,
                 row_pin=None, col_pin=None,
                 shape_type="button", border_thickness=2, board_id=None):

        self.x = x
        self.y = y
        self.size = size
        self.color = color
        self.text = text
        self.image_path = image_path
        self.image = QPixmap(image_path).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation) if image_path else None
        self.width_in_grids = width_in_grids
        self.height_in_grids = height_in_grids
        self.row_pin = row_pin
        self.col_pin = col_pin
        self.shape_type = shape_type   
        self.border_thickness = border_thickness
        self.board_id = board_id 
        

        if image_path:
            self.image = QPixmap(image_path)

            if self.image.isNull():
                print("FAILED loading:", image_path)
                self.image = None
        else:
            self.image = None


    @staticmethod
    def from_dict(data):
        image_path = data.get("image_path", "")

        if image_path:
            base_dir = Path(__file__).resolve().parent.parent.parent  # 1 niveau omhoog
            image_path = base_dir / image_path
            image_path = str(image_path)

        return Shape(
            x=data.get("x", 0),
            y=data.get("y", 0),
            size=data.get("size", 60),
            color=QColor(200, 200, 255),
            text=data.get("text", ""),
            image_path=image_path,
            width_in_grids=data.get("width_in_grids", 1),
            height_in_grids=data.get("height_in_grids", 1),
            row_pin=data.get("row_pin"),
            col_pin=data.get("col_pin"),
            shape_type=data.get("shape_type", "button"),
            border_thickness=data.get("border_thickness", 2)
        )
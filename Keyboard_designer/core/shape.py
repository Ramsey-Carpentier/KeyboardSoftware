from PyQt5.QtGui import QColor, QPixmap
from PyQt5.QtCore import Qt
from pathlib import Path

from .constants import GRID_SIZE, SNAP_STEP, AVAILABLE_ROW_PINS, AVAILABLE_COL_PINS

class Shape:
    def __init__(self, x, y, size=60, color=QColor(200,200,255), text="", image_path="",width_in_grids=1, height_in_grids=1, row_pin=None, col_pin=None, io_expander=None, expander_pin=None, rotary=None, digipot = None):
        self.x = x
        self.y = y
        self.size = size
        self.color = color
        self.text = text
        self.image_path = image_path
        self.image = QPixmap(image_path).scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation) if image_path else None
        self.shape_type = "button"   # of "rectangle"
        self.border_thickness = 2
        self.io_expander = io_expander
        self.expander_pin = expander_pin
        self.rotary = rotary
        self.digipot = digipot


        self.width_in_grids = width_in_grids   # nieuwe attribute
        self.height_in_grids = height_in_grids

        self.row_pin = row_pin
        self.col_pin = col_pin

    def snap_to_grid(self):
        # Zorg dat knoppen altijd in een GRID vakje vallen
        self.x = round(self.x / SNAP_STEP) * SNAP_STEP
        self.y = round(self.y / SNAP_STEP) * SNAP_STEP

    def contains(self, px, py, zoom=1.0):
        x = self.x * zoom
        y = self.y * zoom
        w = self.size * self.width_in_grids * zoom
        h = self.size * self.height_in_grids * zoom
        return x <= px <= x + w and y <= py <= y + h

    def to_dict(self):
        return {
            "x": self.x,
            "y": self.y,
            "image_path": self.image_path,
            "width_in_grids": self.width_in_grids,
            "height_in_grids": self.height_in_grids,
            "text": getattr(self, "text", ""),
            "row_pin": getattr(self, "row_pin", None),
            "col_pin": getattr(self, "col_pin", None),
            "shape_type": self.shape_type,
            "border_thickness": self.border_thickness,
            "io_expander": self.io_expander,
            "expander_pin": self.expander_pin,
            "rotary": self.rotary,
            "digipot": self.digipot,
        }


    @classmethod
    def from_dict(cls, data):
        PROJECT_ROOT = Path(__file__).resolve().parents[2]

        image_path = data.get("image_path", "")

        if image_path:
            filename = Path(image_path).name
            image_path = PROJECT_ROOT / "buttons" / filename

        shape = cls(
            x=data["x"],
            y=data["y"],
            size=60,
            text=data.get("text", ""),
            image_path=str(image_path) if image_path else "",
            width_in_grids=data.get("width_in_grids", 1),
            height_in_grids=data.get("height_in_grids", 1),
            row_pin=data.get("row_pin"),
            col_pin=data.get("col_pin"),
            io_expander=data.get("io_expander"),
            expander_pin=data.get("expander_pin"),
            rotary=data.get("rotary"),
            digipot=data.get("digipot"),
        )

        shape.shape_type = data.get("shape_type", "button")
        shape.border_thickness = data.get("border_thickness", 2)

        return shape

import serial
import time
from PyQt5.QtCore import QThread, pyqtSignal


class SerialWorker(QThread):

    keyPressed = pyqtSignal(int, str, str)   # board_id, row, col
    keyReleased = pyqtSignal(int, str, str)
    adcUpdated = pyqtSignal(int)
    temperatureUpdated = pyqtSignal(float)

    def __init__(self, port):
        super().__init__()
        self.port = port
        self.running = True

    def run(self):
        try:
            ser = serial.Serial(self.port, 115200, timeout=0.1)
        except Exception as e:
            print("Serial error:", e)
            return

        buffer = b""
        last_key = None

        while self.running:

            if not ser.is_open:
                break

            data = ser.read(64)  # vaste chunk
            if data:
                buffer += data

            while b'\n' in buffer:
                frame, buffer = buffer.split(b'\n', 1)

                if not frame:
                    continue

                # Decode
                text = frame.decode('ascii', errors='ignore')

                # Verwijder niet-printbare karakters (zoals \x01)
                text = ''.join(c for c in text if c.isprintable()).strip()

                if not text:
                    continue
                
                # ---- Temperature ----
                if text.startswith("Temperature"):
                    try:
                        value = float(text.split(":")[1])
                        self.temperatureUpdated.emit(value)
                    except:
                        pass
                    continue

                # ---- ADC ----
                if text.startswith("ADC"):
                    try:
                        value = int(text.split(":")[1])
                        self.adcUpdated.emit(value)
                    except:
                        pass
                    continue

                # ---- Key data ----
                if ":" not in text:
                    continue

                board_id = None

                if text.startswith("Left"):
                    board_id = 1
                elif text.startswith("Right"):
                    board_id = 2
                else:
                    continue

                # verwijder "Left:" of "Right:"
                text = text.split(":", 1)[1].strip()

                if ":" not in text:
                    continue

                parts = text.split(":")
                if len(parts) < 2:
                    continue

                row = parts[-2].strip()
                col = parts[-1].strip()

                current_key = (board_id, row, col)

                if last_key != current_key:
                    if last_key:
                        self.keyReleased.emit(*last_key)

                    self.keyPressed.emit(board_id, row, col)
                    last_key = current_key
                                    

    def stop(self):
        self.running = False
        self.wait()
import os
import sys

if __name__ == "__main__":
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    
    from PySide6.QtCore import Qt, QRect
    from PySide6.QtGui import QPixmap, QColor, QPainter, QPainterPath
    from PySide6.QtWidgets import QWidget, QLabel
    import requests
    
    from qfluentwidgets import (setTheme, Theme, CaptionLabel, 
                                TransparentToolButton, FluentIcon)
    setTheme(Theme.DARK)

    from auth import Auth
    from api import LocketAPI

    class LocketWidget(QWidget):
        def __init__(self, moment_data=None):
            super().__init__()
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            
            self.side = 300 
            self.resize(self.side + 20, self.side + 80)
            
            self.init_ui()
            
            if moment_data:
                self.update_data(moment_data)

        def init_ui(self):
            # SỬA LỖI TẠI ĐÂY: Tạo nút không truyền parent vào trước
            self.close_btn = TransparentToolButton() 
            self.close_btn.setParent(self) # Gắn parent sau để né lỗi TypeError
            self.close_btn.setIcon(FluentIcon.CLOSE)
            self.close_btn.setFixedSize(30, 30)
            self.close_btn.move(self.width() - 40, 5)
            self.close_btn.clicked.connect(self.close)

            # Label ảnh hình vuông
            self.img_label = QLabel(self)
            self.img_label.setGeometry(10, 40, self.side, self.side)
            self.img_label.setStyleSheet("background-color: #1a1a1a; border-radius: 20px;")

            # Caption Label
            self.caption_label = CaptionLabel()
            self.caption_label.setParent(self)
            self.caption_label.setGeometry(10, self.side + 45, self.side, 30)
            self.caption_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.caption_label.setTextColor(QColor(255, 255, 255))
            self.caption_label.setWordWrap(True)

        def get_rounded_square_pixmap(self, pixmap, radius):
            """Cắt ảnh thành hình vuông trung tâm và bo góc"""
            w, h = pixmap.width(), pixmap.height()
            min_dim = min(w, h)
            
            # Cắt lấy hình vuông ở giữa
            crop_rect = QRect((w - min_dim) // 2, (h - min_dim) // 2, min_dim, min_dim)
            square_pix = pixmap.copy(crop_rect)
            
            # Scale về kích thước hiển thị (300x300)
            square_pix = square_pix.scaled(self.side, self.side, 
                                           Qt.AspectRatioMode.IgnoreAspectRatio, 
                                           Qt.TransformationMode.SmoothTransformation)
            
            # Vẽ bo góc
            out_pixmap = QPixmap(self.side, self.side)
            out_pixmap.fill(Qt.GlobalColor.transparent)
            
            painter = QPainter(out_pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            path = QPainterPath()
            path.addRoundedRect(0, 0, self.side, self.side, radius, radius)
            painter.setClipPath(path)
            painter.drawPixmap(0, 0, square_pix)
            painter.end()
            
            return out_pixmap

        def update_data(self, moment_json):
            try:
                data = moment_json.get('result', {}).get('data', [{}])[0]
                url = data.get('thumbnail_url')
                if url:
                    res = requests.get(url, timeout=10)
                    raw_pix = QPixmap()
                    raw_pix.loadFromData(res.content)
                    
                    if not raw_pix.isNull():
                        # Bo góc 20px
                        self.img_label.setPixmap(self.get_rounded_square_pixmap(raw_pix, 20))
                
                self.caption_label.setText(data.get('caption', ''))
            except Exception as e:
                print(f"Lỗi hiển thị dữ liệu: {e}")

        def mousePressEvent(self, event):
            if event.button() == Qt.MouseButton.LeftButton:
                self.old_pos = event.globalPosition().toPoint()

        def mouseMoveEvent(self, event):
            if hasattr(self, 'old_pos'):
                delta = event.globalPosition().toPoint() - self.old_pos
                self.move(self.pos() + delta)
                self.old_pos = event.globalPosition().toPoint()

    # Chạy logic
    moment_info = None
    try:
        print("Đang kết nối Locket...")
        email = os.getenv("LOCKET_EMAIL", "")
        password = os.getenv("LOCKET_PASSWORD", "")
        if not email or not password:
            raise ValueError("Missing LOCKET_EMAIL or LOCKET_PASSWORD environment variables")
        auth = Auth(email, password) 
        api = LocketAPI(auth.get_token())
        moment_info = api.getLastMoment()
        print("Đã lấy được ảnh mới nhất!")
    except Exception as e:
        print(f"Lỗi API: {e}")

    w = LocketWidget(moment_info)
    w.show()
    sys.exit(app.exec())
from PySide6.QtCore import Qt
from html import escape
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QMenu

def probe_text(probe):
    if probe["loss"]:
        return "TIMEOUT"
    if probe["latency_ms"] is None:
        return "OK"
    return f'{probe["latency_ms"]} ms'

def probe_color(probe):
    if probe["loss"]:
        return "#F87171"
    value = probe["latency_ms"]
    if value is None:
        return "#FBBF24"
    if value <= 50:
        return "#4ADE80"
    if value <= 100:
        return "#FBBF24"
    return "#F87171"

class NetworkOverlay(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Network Performance Overlay")
        self.setWindowFlags(
            Qt.WindowType.Tool |
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setMinimumHeight(38)
        self._drag_offset = None

        self.layout = QHBoxLayout(self)
        self.layout.setContentsMargins(14, 7, 14, 7)
        self.layout.setSpacing(9)

        self.container = QWidget(self)
        self.container.setObjectName("container")
        inner = QHBoxLayout(self.container)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(9)

        self.status = QLabel("NETWORK  |  Detecting adapters...")
        self.status.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        self.status.setTextFormat(Qt.TextFormat.RichText)
        self.status.setStyleSheet("color:#E5E7EB;")
        inner.addWidget(self.status)

        self.layout.addWidget(self.container)
        self.setStyleSheet("""
            QWidget#container {
                background-color: rgba(13, 10, 22, 224);
                border: 1px solid rgba(255,255,255,28);
                border-radius: 7px;
            }
        """)
        self.resize(430, 42)
        self.move(80, 60)

    def update_networks(self, adapters):
        # Rebuild compact single-line text; both adapter probes remain independently labeled.
        pieces = []
        for a in adapters:
            label = escape(a["kind"])
            gw = a["gateway"]
            net = a["internet"]
            gw_value = escape(probe_text(gw))
            net_value = escape(probe_text(net))
            gw_color = probe_color(gw)
            net_color = probe_color(net)
            pieces.append(
                f'<span style="color:#E5E7EB">{label}</span>  '
                f'<span style="color:#9CA3AF">GW</span> '
                f'<span style="color:{gw_color}">{gw_value}</span>  '
                f'<span style="color:#9CA3AF">NET</span> '
                f'<span style="color:{net_color}">{net_value}</span>'
            )
        if not pieces:
            self.status.setText('<span style="color:#E5E7EB">NETWORK  |  No active IPv4 gateway</span>')
        else:
            self.status.setText('   <span style="color:#77717F">|</span>   '.join(pieces))
        self.adjustSize()
        self.setMinimumWidth(260)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
        elif event.button() == Qt.MouseButton.RightButton:
            menu = QMenu(self)
            quit_action = menu.addAction("Exit")
            if menu.exec(event.globalPosition().toPoint()) == quit_action:
                from PySide6.QtWidgets import QApplication
                QApplication.quit()

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_offset = None

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from overlay import NetworkOverlay
from monitor import NetworkMonitor

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Network Performance Overlay")
    app.setQuitOnLastWindowClosed(False)

    overlay = NetworkOverlay()
    monitor = NetworkMonitor()

    monitor.updated.connect(overlay.update_networks)
    monitor.start()
    overlay.show()

    def shutdown():
        monitor.stop()

    app.aboutToQuit.connect(shutdown)
    sys.exit(app.exec())

if __name__ == "__main__":
    main()

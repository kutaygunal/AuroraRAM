"""Aurora RAM — sleek live memory monitor."""

import sys
import os
import ctypes

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QRadialGradient, QLinearGradient, QBrush, QPen
from PySide6.QtWidgets import QApplication

from window import AuroraWindow
from theme import C, rounded_path
from PySide6.QtCore import QRectF

APP_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = getattr(sys, "_MEIPASS", APP_DIR)
ICON_PNG = os.path.join(BASE_DIR, "app_icon_256.png")
ICON_ICO = os.path.join(BASE_DIR, "app.ico")


def make_icon():
    # PNG works reliably with Qt on Windows; .ico as fallback.
    for path in (ICON_PNG, ICON_ICO):
        if os.path.exists(path):
            icon = QIcon(path)
            if not icon.isNull():
                return icon
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = rounded_path(QRectF(2, 2, 60, 60), 16)
    g = QLinearGradient(0, 0, 64, 64)
    g.setColorAt(0.0, QColor("#0B0E17"))
    g.setColorAt(1.0, QColor("#151A2A"))
    p.fillPath(path, g)
    ring = QRectF(12, 12, 40, 40)
    p.setPen(QPen(QColor(255, 255, 255, 28), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawArc(ring, 0, 360 * 16)
    cg = QLinearGradient(0, 0, 64, 64)
    cg.setColorAt(0.0, C.cyan)
    cg.setColorAt(1.0, C.magenta)
    p.setPen(QPen(QBrush(cg), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.drawArc(ring, 90 * 16, -230 * 16)
    p.setBrush(C.text)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QRectF(28, 28, 8, 8))
    p.end()
    return QIcon(pm)


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName("Aurora RAM")
    app.setOrganizationName("Aurora")

    win = AuroraWindow()
    # Qt taskbar icon: use PNG (reliable on Windows; .ico can be ignored).
    icon = make_icon()
    app.setWindowIcon(icon)
    win.setWindowIcon(icon)

    # Optional snapshot mode for UI verification: python main.py --snapshot out.png [ms]
    args = sys.argv[1:]
    if "--snapshot" in args:
        idx = args.index("--snapshot")
        out = args[idx + 1] if idx + 1 < len(args) else "snapshot.png"
        delay = 2200
        if idx + 2 < len(args):
            try:
                delay = int(args[idx + 2])
            except ValueError:
                pass
        win.show()

        def grab():
            win.grab().save(out)
            app.quit()

        QTimer.singleShot(delay, grab)
        sys.exit(app.exec())

    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

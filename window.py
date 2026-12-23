"""Main window for Aurora RAM."""

import ctypes
import os
import sys
from collections import deque

from PySide6.QtCore import Qt, QRectF, QTimer, QThread, Signal, QPointF
from PySide6.QtGui import (QPainter, QColor, QLinearGradient, QRadialGradient,
                           QBrush, QPen)
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QApplication, QSizePolicy)

from theme import C, font, display_font, rounded_path, accent_pair
from metrics import sample as sample_memory, fmt_gb
from widgets import (GlassCard, Chip, HeroDonut, MiniStatCard, Sparkline,
                     ProcessCard, TitleBar, FooterBar)


def make_label(text, size, color: QColor, weight=500, spacing=1.5, family=None):
    lbl = QLabel(text)
    if family:
        f = display_font(size, font_weight(weight), spacing)
    else:
        f = font(size, font_weight(weight), spacing)
    lbl.setFont(f)
    lbl.setStyleSheet(f"color: rgba({color.red()},{color.green()},{color.blue()},{color.alpha()}); background: transparent;")
    lbl.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
    return lbl


def font_weight(w):
    from PySide6.QtGui import QFont
    table = [
        (100, QFont.Weight.Thin), (200, QFont.Weight.ExtraLight),
        (300, QFont.Weight.Light), (400, QFont.Weight.Normal),
        (500, QFont.Weight.Medium), (600, QFont.Weight.DemiBold),
        (700, QFont.Weight.Bold), (800, QFont.Weight.ExtraBold),
        (900, QFont.Weight.Black),
    ]
    best = QFont.Weight.Normal
    best_diff = 9999
    for val, enum in table:
        d = abs(val - w)
        if d < best_diff:
            best, best_diff = enum, d
    return best


class SamplerThread(QThread):
    sample_ready = Signal(dict)

    def run(self):
        while not self.isInterruptionRequested():
            try:
                self.sample_ready.emit(sample_memory())
            except Exception:
                pass
            for _ in range(20):  # ~1 s in 50 ms steps, responsive to stop
                if self.isInterruptionRequested():
                    return
                self.msleep(50)


class AuroraWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._dwm_applied = False
        self._history = deque(maxlen=60)
        self._seeded = False

        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("Aurora RAM")

        # Fixed size: one quarter of the primary monitor (half width x half height).
        screen = QApplication.primaryScreen()
        geo = screen.geometry()
        w, h = max(640, geo.width() // 2), max(360, geo.height() // 2)
        self._w, self._h = w, h
        self.setFixedSize(w, h)
        avail = screen.availableGeometry()
        self.move(avail.x() + avail.width() - w, avail.y())

        self._build_ui()
        self._start_sampler()

    # ------------------------------------------------------------------ UI ---
    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 8, 16, 10)
        root.setSpacing(6)

        self.title_bar = TitleBar(self)
        self.title_bar.pinToggled = self._set_pinned
        self.title_bar.minClicked = self.showMinimized
        self.title_bar.closeClicked = self.close
        root.addWidget(self.title_bar)

        content = QHBoxLayout()
        content.setSpacing(12)
        root.addLayout(content, 1)

        # ---------------- Left hero card ----------------
        self.left_card = GlassCard(self, radius=20)
        content.addWidget(self.left_card, 1)
        left = QVBoxLayout(self.left_card)
        left.setContentsMargins(18, 14, 18, 14)
        left.setSpacing(8)

        head = QHBoxLayout()
        head.setContentsMargins(2, 0, 2, 0)
        head.addWidget(make_label("PHYSICAL MEMORY", 10.0, C.muted, 650, 2.0))
        head.addStretch(1)
        head.addWidget(make_label("LIVE  ·  1 Hz", 9.0, C.dim, 600, 1.4))
        left.addLayout(head)

        self.hero = HeroDonut(self)
        self.hero.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        left.addWidget(self.hero, 1)

        chips = QHBoxLayout()
        chips.setSpacing(8)
        self.chip_used = Chip("USED")
        self.chip_avail = Chip("AVAILABLE")
        self.chip_total = Chip("TOTAL")
        chips.addWidget(self.chip_used, 1)
        chips.addWidget(self.chip_avail, 1)
        chips.addWidget(self.chip_total, 1)
        left.addLayout(chips)

        hist_head = QHBoxLayout()
        hist_head.setContentsMargins(2, 2, 2, 0)
        hist_head.addWidget(make_label("60 SECOND HISTORY", 8.5, C.dim, 650, 1.6))
        hist_head.addStretch(1)
        hist_head.addWidget(make_label("AUTO SCALE", 8.0, C.dim, 550, 1.2))
        left.addLayout(hist_head)

        self.spark = Sparkline(self)
        self.spark.setFixedHeight(68)
        left.addWidget(self.spark)

        # ---------------- Right column ----------------
        right_host = QWidget(self)
        right_host.setFixedWidth(336)
        right_host.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        right = QVBoxLayout(right_host)
        right.setSpacing(10)
        right.setContentsMargins(0, 0, 0, 0)
        content.addWidget(right_host, 0)

        self.card_commit = MiniStatCard("COMMITTED", "COMMIT CHARGE", right_host)
        self.card_commit.setFixedHeight(128)
        self.card_commit.set_value(0, "-- / -- GB", colors=(C.amber, C.magenta))
        right.addWidget(self.card_commit)

        self.card_pagefile = MiniStatCard("PAGEFILE", "SYSTEM SWAP", right_host)
        self.card_pagefile.setFixedHeight(128)
        self.card_pagefile.set_value(0, "-- / -- GB", colors=(C.teal, C.cyan))
        right.addWidget(self.card_pagefile)

        self.card_procs = ProcessCard(right_host)
        self.card_procs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        right.addWidget(self.card_procs, 1)

        # ---------------- Footer ----------------
        self.footer = FooterBar(self)
        root.addWidget(self.footer)

    def _start_sampler(self):
        self.sampler = SamplerThread(self)
        self.sampler.sample_ready.connect(self._on_sample)
        self.sampler.start()

    # ------------------------------------------------------------ Data ------
    def _on_sample(self, data: dict):
        pct = data["percent"]
        if not self._seeded:
            self._history.extend([pct] * 60)
            self._seeded = True
        self._history.append(pct)

        self.hero.set_value(pct, f"{fmt_gb(data['used'])} / {fmt_gb(data['total'])}")
        self.chip_used.set_value(fmt_gb(data["used"]))
        self.chip_avail.set_value(fmt_gb(data["avail"]))
        self.chip_total.set_value(fmt_gb(data["total"]))

        self.card_commit.set_value(
            data["commit_pct"],
            f"{fmt_gb(data['commit_used'])} / {fmt_gb(data['commit_limit'])}",
            colors=(C.amber, C.magenta),
        )

        if data["pf_total"] > 0:
            self.card_pagefile.set_value(
                data["pf_pct"],
                f"{fmt_gb(data['pf_used'])} / {fmt_gb(data['pf_total'])}",
                colors=(C.teal, C.cyan),
            )
        else:
            self.card_pagefile.set_value(0, "Disabled", percent_text="OFF",
                                         colors=(C.muted, C.dim))

        self.card_procs.set_items(data["top"])
        self.spark.set_data(self._history)
        self.footer.set_stats(data["total"], data["used"], data["avail"])

    # ------------------------------------------------------------ Window -----
    def _set_pinned(self, checked: bool):
        geo = self.geometry()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(checked))
        self.show()
        self.setGeometry(geo)
        if checked:
            self.raise_()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._dwm_applied:
            self._apply_dwm()
            self._dwm_applied = True
        self._apply_icon()
        # The taskbar button can be created before showEvent finishes;
        # re-apply once the window is on screen so it picks up the icon.
        QTimer.singleShot(80, self._apply_icon)

    def _apply_icon(self):
        """Set the native window icon directly (reliable in the taskbar for pythonw)."""
        if sys.platform != "win32":
            return
        try:
            base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            ico = os.path.join(base, "app.ico")
            hwnd = int(self.winId())
            user32 = ctypes.windll.user32
            # Frameless Qt windows are WS_POPUP and get no taskbar button.
            # Add WS_EX_APPWINDOW so the app shows on the taskbar with its icon.
            user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
            user32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
            user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
            user32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
            if not (ex & WS_EX_APPWINDOW):
                user32.SetWindowLongPtrW(hwnd, GWL_EXSTYLE, ex | WS_EX_APPWINDOW)
                user32.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x0027)  # FRAMECHANGED, NOSIZE/NOMOVE/NOZORDER

            if getattr(sys, "frozen", False):
                # Use the icon embedded in the EXE (PyInstaller resource).
                shell32 = ctypes.windll.shell32
                shell32.ExtractIconExW.argtypes = [ctypes.c_wchar_p, ctypes.c_int,
                                                   ctypes.POINTER(ctypes.c_void_p),
                                                   ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint]
                big = ctypes.c_void_p()
                small = ctypes.c_void_p()
                shell32.ExtractIconExW(sys.executable, 0, ctypes.byref(big), ctypes.byref(small), 1)
                user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                                ctypes.c_void_p, ctypes.c_void_p]
                if big.value:
                    user32.SendMessageW(hwnd, 0x0080, 1, big.value)
                if small.value:
                    user32.SendMessageW(hwnd, 0x0080, 0, small.value)
                return

            if not os.path.exists(ico):
                return
            IMAGE_ICON, LR_LOADFROMFILE, LR_DEFAULTSIZE = 1, 0x10, 0x40
            WM_SETICON, ICON_SMALL, ICON_BIG = 0x0080, 0, 1
            user32.LoadImageW.restype = ctypes.c_void_p
            user32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint,
                                          ctypes.c_int, ctypes.c_int, ctypes.c_uint]
            big = user32.LoadImageW(None, ico, IMAGE_ICON, 0, 0,
                                     LR_LOADFROMFILE | LR_DEFAULTSIZE)
            small = user32.LoadImageW(None, ico, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
            user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint,
                                            ctypes.c_void_p, ctypes.c_void_p]
            if big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, big)
            if small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, small)
        except Exception:
            pass

    def _apply_dwm(self):
        if sys.platform != "win32":
            return
        try:
            hwnd = int(self.winId())
            dwmapi = ctypes.windll.dwmapi
            dark = ctypes.c_int(1)
            dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
            corner = ctypes.c_int(2)  # DWMWCP_ROUND
            dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner), ctypes.sizeof(corner))
        except Exception:
            pass

    def closeEvent(self, event):
        try:
            self.sampler.requestInterruption()
            self.sampler.wait(1500)
        except Exception:
            pass
        super().closeEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        r = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
        path = rounded_path(r, 18)

        bg = QLinearGradient(0, 0, w * 0.35, h)
        bg.setColorAt(0.0, C.bg_top)
        bg.setColorAt(1.0, C.bg_bottom)
        p.fillPath(path, bg)

        p.save()
        p.setClipPath(path)

        def blob(cx, cy, radius, color: QColor, alpha):
            g = QRadialGradient(QPointF(cx, cy), radius)
            c0 = QColor(color)
            c0.setAlpha(alpha)
            g.setColorAt(0.0, c0)
            c1 = QColor(color)
            c1.setAlpha(0)
            g.setColorAt(1.0, c1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(g))
            p.drawEllipse(QPointF(cx, cy), radius, radius)

        blob(w * 0.14, h * 0.02, w * 0.52, C.cyan, 46)
        blob(w * 0.88, h * 0.10, w * 0.46, C.violet, 54)
        blob(w * 0.72, h * 1.0, w * 0.48, C.magenta, 28)
        blob(w * 0.05, h * 0.92, w * 0.36, C.teal, 18)

        # Top glass sheen
        sheen = QLinearGradient(0, 0, 0, h * 0.32)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 12))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(0, 0, w, h * 0.32), sheen)
        p.restore()

        border = QLinearGradient(0, 0, w, h)
        border.setColorAt(0.0, QColor(255, 255, 255, 60))
        border.setColorAt(0.4, QColor(255, 255, 255, 16))
        border.setColorAt(1.0, QColor(255, 255, 255, 8))
        p.setPen(QPen(QBrush(border), 1.1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)

"""Custom painted widgets for Aurora RAM."""

import math
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer, QSize
from PySide6.QtGui import (QPainter, QPen, QBrush, QColor, QLinearGradient,
                           QConicalGradient, QRadialGradient, QPainterPath,
                           QFontMetricsF, QPolygonF)
from PySide6.QtWidgets import QWidget, QAbstractButton

from theme import C, font, display_font, rounded_path, accent_pair
from metrics import fmt_gb, fmt_gb2


def paint_glass(widget, radius=20):
    p = QPainter(widget)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    w, h = widget.width(), widget.height()
    r = QRectF(0.5, 0.5, w - 1.0, h - 1.0)
    path = rounded_path(r, radius)

    bg = QLinearGradient(0, 0, 0, h)
    bg.setColorAt(0.0, C.card_top)
    bg.setColorAt(1.0, C.card_bottom)
    p.fillPath(path, bg)

    # Soft top-left highlight inside the glass
    glow = QRadialGradient(QPointF(w * 0.15, 0), max(w, h) * 0.65)
    c = QColor(255, 255, 255, 20)
    glow.setColorAt(0.0, c)
    glow.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.save()
    p.setClipPath(path)
    p.fillRect(0, 0, w, h, glow)
    p.restore()

    border = QLinearGradient(0, 0, w, h)
    border.setColorAt(0.0, C.card_border_hi)
    border.setColorAt(0.45, QColor(255, 255, 255, 14))
    border.setColorAt(1.0, C.card_border_lo)
    p.setPen(QPen(QBrush(border), 1.0))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)


class GlassCard(QWidget):
    def __init__(self, parent=None, radius=20):
        super().__init__(parent)
        self.radius = radius
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)

    def paintEvent(self, event):
        paint_glass(self, self.radius)


class Chip(QWidget):
    """Compact stat pill: small uppercase label + value."""

    def __init__(self, label, value="--", parent=None):
        super().__init__(parent)
        self._label = label
        self._value = value
        self.setMinimumHeight(44)
        self.setMaximumHeight(46)

    def set_value(self, value):
        if value != self._value:
            self._value = value
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        path = rounded_path(r, 12)
        p.fillPath(path, QColor(255, 255, 255, 10))
        p.setPen(QPen(QColor(255, 255, 255, 18), 1.0))
        p.drawPath(path)

        p.setFont(font(8.5, font_weight(600), 1.4))
        p.setPen(C.dim)
        p.drawText(QRectF(0, 5, self.width(), 13), Qt.AlignmentFlag.AlignCenter, self._label)

        p.setFont(display_font(14.5, font_weight(650), 0.2))
        p.setPen(C.text)
        p.drawText(QRectF(0, 19, self.width(), 20), Qt.AlignmentFlag.AlignCenter, self._value)


def font_weight(w):
    from PySide6.QtGui import QFont
    table = [
        (100, QFont.Weight.Thin), (200, QFont.Weight.ExtraLight),
        (300, QFont.Weight.Light), (400, QFont.Weight.Normal),
        (500, QFont.Weight.Medium), (600, QFont.Weight.DemiBold),
        (700, QFont.Weight.Bold), (800, QFont.Weight.ExtraBold),
        (900, QFont.Weight.Black),
    ]
    best, best_diff = QFont.Weight.Normal, 9999
    for val, enum in table:
        d = abs(val - w)
        if d < best_diff:
            best, best_diff = enum, d
    return best


class HeroDonut(QWidget):
    """Large animated RAM donut with ticks, glow and center readout."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 240)
        self.target = 0.0
        self.display = 0.0
        self.value_text = "-- / -- GB"
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def set_value(self, percent: float, value_text: str):
        self.target = max(0.0, min(100.0, percent))
        self.value_text = value_text
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def _tick(self):
        diff = self.target - self.display
        if abs(diff) < 0.03:
            self.display = self.target
            self._timer.stop()
        else:
            self.display += diff * 0.16
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        side = min(w, h)
        cx, cy = w / 2.0, h / 2.0
        outer_r = side / 2.0 - 5.0
        arc_r = outer_r - 18.0
        pen_w = max(13.0, side * 0.056)
        pct = self.display
        c1, c2 = accent_pair(pct)

        # Tick ring (subtle instrument feel)
        ticks = 72
        for i in range(ticks):
            ang = math.radians(90 - i * 360.0 / ticks)
            major = (i % 6 == 0)
            r1 = outer_r - (8.0 if major else 10.5)
            r2 = outer_r - 1.0
            col = QColor(C.tick)
            if major:
                col = QColor(255, 255, 255, 40)
            is_active = (i / ticks * 100.0) <= pct
            if is_active:
                col = QColor(c2)
                col.setAlpha(120 if major else 55)
            p.setPen(QPen(col, 1.35 if major else 1.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(cx + r1 * math.cos(ang), cy - r1 * math.sin(ang)),
                       QPointF(cx + r2 * math.cos(ang), cy - r2 * math.sin(ang)))

        arc_rect = QRectF(cx - arc_r, cy - arc_r, arc_r * 2, arc_r * 2)

        # Track
        p.setPen(QPen(C.track, pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(arc_rect)

        # Inner ambient glow
        glow = QRadialGradient(QPointF(cx, cy), arc_r - pen_w * 0.6)
        gc = QColor(c2)
        gc.setAlpha(34)
        glow.setColorAt(0.0, gc)
        glow.setColorAt(0.72, QColor(c2.red(), c2.green(), c2.blue(), 8))
        glow.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(glow))
        inner_r = arc_r - pen_w * 0.62
        p.drawEllipse(QPointF(cx, cy), inner_r, inner_r)

        # Thin inner ring
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 16), 1.0))
        p.drawEllipse(QPointF(cx, cy), inner_r - 5, inner_r - 5)

        # Value arc
        span = max(0.15, min(359.6, pct / 100.0 * 360.0))

        # Halo layers
        for width_mul, alpha in ((2.5, 10), (1.7, 18), (1.25, 30)):
            hc = QColor(c1)
            hc.setAlpha(alpha)
            p.setPen(QPen(hc, pen_w * width_mul, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(arc_rect, 90 * 16, int(-span * 16))

        grad = QConicalGradient(QPointF(cx, cy), 90.0)
        grad.setColorAt(0.0, c1)
        grad.setColorAt(0.5, c2)
        grad.setColorAt(1.0, c1)
        p.setPen(QPen(QBrush(grad), pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(arc_rect, 90 * 16, int(-span * 16))

        # Glowing tip
        theta = math.radians(90.0 - span)
        tip = QPointF(cx + arc_r * math.cos(theta), cy - arc_r * math.sin(theta))
        halo = QRadialGradient(tip, pen_w * 1.9)
        hc2 = QColor(c2)
        hc2.setAlpha(190)
        halo.setColorAt(0.0, hc2)
        halo.setColorAt(0.45, QColor(c2.red(), c2.green(), c2.blue(), 70))
        halo.setColorAt(1.0, QColor(c2.red(), c2.green(), c2.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(tip, pen_w * 1.9, pen_w * 1.9)
        p.setBrush(QColor(255, 255, 255, 235))
        p.drawEllipse(tip, pen_w * 0.28, pen_w * 0.28)

        # Center readout
        p.setPen(C.text)
        p.setFont(display_font(side * 0.205, font_weight(650), -0.5))
        p.drawText(QRectF(cx - side * 0.38, cy - side * 0.21, side * 0.76, side * 0.28),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignBottom,
                   f"{pct:.0f}%")

        p.setPen(C.muted)
        p.setFont(font(10.0, font_weight(600), 2.2))
        p.drawText(QRectF(cx - 100, cy + side * 0.08, 200, 16),
                   Qt.AlignmentFlag.AlignCenter, "RAM IN USE")

        p.setPen(C.text_soft)
        p.setFont(display_font(13.5, font_weight(500), 0.3))
        p.drawText(QRectF(cx - 110, cy + side * 0.08 + 18, 220, 20),
                   Qt.AlignmentFlag.AlignCenter, self.value_text)


class MiniStatCard(GlassCard):
    """Compact card with a small ring gauge and two-line readout."""

    def __init__(self, title, subtitle, parent=None):
        super().__init__(parent, radius=18)
        self.title = title
        self.subtitle = subtitle
        self.target = 0.0
        self.display = 0.0
        self.percent_text = "0%"
        self.value_text = "-- / -- GB"
        self.c1, self.c2 = C.amber, C.magenta
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def set_value(self, percent: float, value_text: str, percent_text=None,
                  colors=None):
        self.target = max(0.0, min(100.0, percent))
        self.value_text = value_text
        self.percent_text = percent_text if percent_text is not None else f"{self.target:.0f}%"
        if colors:
            self.c1, self.c2 = colors
        if not self._timer.isActive():
            self._timer.start()
        self.update()

    def _tick(self):
        diff = self.target - self.display
        if abs(diff) < 0.03:
            self.display = self.target
            self._timer.stop()
        else:
            self.display += diff * 0.18
        self.update()

    def paintEvent(self, event):
        paint_glass(self, 18)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cy = h / 2.0

        # Ring
        cx = 54.0
        rr = 29.0
        pen_w = 7.5
        rect = QRectF(cx - rr, cy - rr, rr * 2, rr * 2)
        p.setPen(QPen(C.track, pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(rect)

        pct = self.display
        span = max(0.1, min(359.6, pct / 100.0 * 360.0))
        grad = QConicalGradient(QPointF(cx, cy), 90.0)
        grad.setColorAt(0.0, self.c1)
        grad.setColorAt(0.55, self.c2)
        grad.setColorAt(1.0, self.c1)
        for width_mul, alpha in ((1.9, 16), (1.3, 30)):
            hc = QColor(self.c1)
            hc.setAlpha(alpha)
            p.setPen(QPen(hc, pen_w * width_mul, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawArc(rect, 90 * 16, int(-span * 16))
        p.setPen(QPen(QBrush(grad), pen_w, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawArc(rect, 90 * 16, int(-span * 16))

        p.setPen(C.text)
        p.setFont(display_font(14.5, font_weight(650), 0.0))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.percent_text)

        # Texts
        x = 106.0
        p.setPen(C.muted)
        p.setFont(font(10.0, font_weight(650), 1.7))
        p.drawText(QRectF(x, cy - 33, w - x - 26, 14),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.title)

        p.setPen(C.text)
        p.setFont(display_font(16.5, font_weight(600), 0.2))
        p.drawText(QRectF(x, cy - 15, w - x - 18, 24),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.value_text)

        p.setPen(C.dim)
        p.setFont(font(9.5, font_weight(500), 0.6))
        p.drawText(QRectF(x, cy + 13, w - x - 18, 16),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.subtitle)

        # Accent status dot
        dot = QPointF(w - 20, 20)
        halo = QRadialGradient(dot, 11)
        hc = QColor(self.c2)
        hc.setAlpha(120)
        halo.setColorAt(0.0, hc)
        halo.setColorAt(1.0, QColor(self.c2.red(), self.c2.green(), self.c2.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(dot, 11, 11)
        p.setBrush(self.c2)
        p.drawEllipse(dot, 3.1, 3.1)


class Sparkline(QWidget):
    """Smooth filled 60-sample history graph with adaptive range."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.data = []
        self.setMinimumHeight(64)

    def set_data(self, data):
        self.data = list(data)
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        panel = QRectF(0.5, 0.5, w - 1, h - 1)
        path = rounded_path(panel, 12)
        p.fillPath(path, QColor(255, 255, 255, 6))
        p.setPen(QPen(QColor(255, 255, 255, 12), 1.0))
        p.drawPath(path)

        pad_l, pad_r, pad_t, pad_b = 14.0, 46.0, 12.0, 12.0
        x0, x1 = pad_l, w - pad_r
        y0, y1 = pad_t, h - pad_b

        # Grid
        p.setPen(QPen(C.grid, 1.0))
        for i in range(3):
            gy = y0 + (y1 - y0) * i / 2.0
            p.drawLine(QPointF(x0, gy), QPointF(x1, gy))

        n = len(self.data)
        if n < 2:
            p.setPen(C.dim)
            p.setFont(font(9.5, font_weight(500), 0.6))
            p.drawText(QRectF(x0, 0, x1 - x0, h), Qt.AlignmentFlag.AlignCenter,
                       "collecting samples…")
            return

        lo = min(self.data) - 1.5
        hi = max(self.data) + 1.5
        if hi - lo < 8.0:
            mid = (hi + lo) / 2.0
            lo, hi = mid - 4.0, mid + 4.0
        lo = max(0.0, lo)
        hi = min(100.0, hi)
        if hi - lo < 0.001:
            hi = lo + 1.0

        slots = 60
        start_slot = slots - min(n, slots)
        pts = []
        for i, v in enumerate(self.data[-slots:]):
            slot = start_slot + i
            x = x0 + (slot / (slots - 1)) * (x1 - x0)
            y = y1 - ((v - lo) / (hi - lo)) * (y1 - y0)
            pts.append(QPointF(x, y))

        # Smooth path
        line = QPainterPath()
        line.moveTo(pts[0])
        for i in range(1, len(pts)):
            prev, cur = pts[i - 1], pts[i]
            mid = QPointF((prev.x() + cur.x()) / 2.0, (prev.y() + cur.y()) / 2.0)
            if i == 1:
                line.lineTo(mid)
            else:
                line.quadTo(prev, mid)
        line.lineTo(pts[-1])

        area = QPainterPath(line)
        area.lineTo(pts[-1].x(), y1)
        area.lineTo(pts[0].x(), y1)
        area.closeSubpath()

        fill = QLinearGradient(0, y0, 0, y1)
        c_top = QColor(C.cyan)
        c_top.setAlpha(72)
        c_bot = QColor(C.violet)
        c_bot.setAlpha(0)
        fill.setColorAt(0.0, c_top)
        fill.setColorAt(1.0, c_bot)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(fill))
        p.drawPath(area)

        lg = QLinearGradient(x0, 0, x1, 0)
        lg.setColorAt(0.0, C.cyan)
        lg.setColorAt(0.55, C.violet)
        lg.setColorAt(1.0, C.magenta)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QBrush(lg), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.drawPath(line)

        # Last point glow
        last = pts[-1]
        halo = QRadialGradient(last, 9)
        hc = QColor(C.magenta)
        hc.setAlpha(170)
        halo.setColorAt(0.0, hc)
        halo.setColorAt(1.0, QColor(C.magenta.red(), C.magenta.green(), C.magenta.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(last, 9, 9)
        p.setBrush(C.text)
        p.drawEllipse(last, 2.4, 2.4)

        # Min/max labels
        p.setPen(C.dim)
        p.setFont(font(8.5, font_weight(500), 0.2))
        p.drawText(QRectF(x1 + 6, y0 - 5, 40, 12), Qt.AlignmentFlag.AlignLeft, f"{hi:.0f}%")
        p.drawText(QRectF(x1 + 6, y1 - 8, 40, 12), Qt.AlignmentFlag.AlignLeft, f"{lo:.0f}%")


class ProcessCard(GlassCard):
    """Top process list by private memory."""

    def __init__(self, parent=None):
        super().__init__(parent, radius=18)
        self.items = []
        self.setMinimumHeight(140)

    def set_items(self, items):
        self.items = items
        self.update()

    def paintEvent(self, event):
        paint_glass(self, 18)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()

        p.setPen(C.muted)
        p.setFont(font(10.0, font_weight(650), 1.7))
        p.drawText(QRectF(18, 14, w - 120, 14),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "TOP PROCESSES")
        p.setPen(C.dim)
        p.setFont(font(8.0, font_weight(600), 1.1))
        p.drawText(QRectF(w - 118, 14, 100, 14),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "PRIVATE MEMORY")

        if not self.items:
            p.setPen(C.dim)
            p.setFont(font(9.5))
            p.drawText(QRectF(18, 40, w - 36, h - 50), Qt.AlignmentFlag.AlignCenter, "sampling…")
            return

        max_val = max(v for _, v in self.items) or 1
        top_y = 38.0
        row_h = max(19.0, (h - top_y - 10.0) / 5.0)
        fm_name = QFontMetricsF(font(10.5, font_weight(550), 0.1))
        name_start = 35.0
        name_w = 96.0
        val_w = 56.0
        bx1 = name_start + name_w + 10.0
        bx2 = w - 18.0 - val_w - 8.0

        for i, (name, val) in enumerate(self.items[:5]):
            cy = top_y + row_h * i + row_h / 2.0

            # rank
            p.setPen(C.dim)
            p.setFont(font(8.5, font_weight(600), 0.3))
            p.drawText(QRectF(18, cy - 8, 16, 16),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       f"{i + 1:02d}")

            # name
            p.setPen(C.text_soft if i == 0 else C.muted)
            p.setFont(font(10.5, font_weight(600 if i == 0 else 500), 0.1))
            elided = fm_name.elidedText(name, Qt.TextElideMode.ElideRight, name_w - 2)
            p.drawText(QRectF(name_start, cy - 9, name_w, 18),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, elided)

            # bar
            bw = max(10.0, bx2 - bx1)
            bh = 5.0
            br = QRectF(bx1, cy - bh / 2.0, bw, bh)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(255, 255, 255, 16))
            p.drawRoundedRect(br, 2.5, 2.5)
            frac = max(0.03, min(1.0, val / max_val))
            fr = QRectF(bx1, cy - bh / 2.0, bw * frac, bh)
            bg = QLinearGradient(bx1, 0, bx1 + bw, 0)
            bg.setColorAt(0.0, C.cyan)
            bg.setColorAt(1.0, C.violet)
            p.setBrush(QBrush(bg))
            p.drawRoundedRect(fr, 2.5, 2.5)

            # value
            p.setPen(C.text if i == 0 else C.text_soft)
            p.setFont(display_font(10.5, font_weight(600), 0.1))
            vtxt = fmt_gb2(val) if val >= 1024 ** 3 else f"{val / (1024 ** 2):.0f} MB"
            p.drawText(QRectF(w - 18 - val_w, cy - 9, val_w, 18),
                       Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, vtxt)


class IconButton(QAbstractButton):
    """Minimal custom-painted title-bar button."""

    def __init__(self, kind: str, parent=None, checkable=False):
        super().__init__(parent)
        self.kind = kind
        self._hover = False
        self.setCheckable(checkable)
        self.setFixedSize(32, 32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        if kind == "pin":
            self.setToolTip("Always on top")
        elif kind == "min":
            self.setToolTip("Minimize")
        elif kind == "close":
            self.setToolTip("Close")

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0

        if self._hover:
            if self.kind == "close":
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 92, 126, 70))
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(255, 255, 255, 20))
            p.drawEllipse(QPointF(cx, cy), 13.5, 13.5)

        active_pin = self.kind == "pin" and self.isChecked()
        col = C.cyan if active_pin else (C.text if self._hover else C.muted)
        pen = QPen(col, 1.7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)

        if self.kind == "pin":
            if active_pin:
                halo = QRadialGradient(QPointF(cx, cy), 13)
                hc = QColor(C.cyan)
                hc.setAlpha(70)
                halo.setColorAt(0.0, hc)
                halo.setColorAt(1.0, QColor(C.cyan.red(), C.cyan.green(), C.cyan.blue(), 0))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QBrush(halo))
                p.drawEllipse(QPointF(cx, cy), 13, 13)
            p.setPen(pen)
            p.setBrush(QBrush(col) if active_pin else Qt.BrushStyle.NoBrush)
            head = QRectF(cx - 4.6, cy - 8.5, 9.2, 9.2)
            p.drawEllipse(head)
            p.setPen(pen)
            p.drawLine(QPointF(cx, cy + 0.5), QPointF(cx, cy + 8.0))
            p.drawLine(QPointF(cx - 2.2, cy + 3.0), QPointF(cx + 2.2, cy + 3.0))
        elif self.kind == "min":
            p.setPen(pen)
            p.drawLine(QPointF(cx - 5.5, cy + 2.5), QPointF(cx + 5.5, cy + 2.5))
        elif self.kind == "close":
            p.setPen(pen)
            p.drawLine(QPointF(cx - 4.8, cy - 4.8), QPointF(cx + 4.8, cy + 4.8))
            p.drawLine(QPointF(cx + 4.8, cy - 4.8), QPointF(cx - 4.8, cy + 4.8))


class TitleBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self.pinBtn = IconButton("pin", self, checkable=True)
        self.pinBtn.setChecked(True)
        self.minBtn = IconButton("min", self)
        self.closeBtn = IconButton("close", self)
        self.pinToggled = None
        self.minClicked = None
        self.closeClicked = None
        self.pinBtn.clicked.connect(lambda checked: self.pinToggled and self.pinToggled(checked))
        self.minBtn.clicked.connect(lambda: self.minClicked and self.minClicked())
        self.closeBtn.clicked.connect(lambda: self.closeClicked and self.closeClicked())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        x = self.width() - 10 - 32 * 3 - 4 * 2
        y = (self.height() - 32) // 2
        self.pinBtn.move(x, y)
        self.minBtn.move(x + 36, y)
        self.closeBtn.move(x + 72, y)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        h = self.height()
        cy = h / 2.0

        # Glowing status dot
        dot = QPointF(22, cy)
        halo = QRadialGradient(dot, 12)
        hc = QColor(C.cyan)
        hc.setAlpha(130)
        halo.setColorAt(0.0, hc)
        halo.setColorAt(1.0, QColor(C.cyan.red(), C.cyan.green(), C.cyan.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(dot, 12, 12)
        p.setBrush(C.cyan)
        p.drawEllipse(dot, 3.4, 3.4)

        p.setPen(C.text)
        title_f = font(12.5, font_weight(700), 1.9)
        p.setFont(title_f)
        p.drawText(QRectF(36, 0, 170, h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "AURORA RAM")
        tw = QFontMetricsF(title_f).horizontalAdvance("AURORA RAM")

        p.setPen(C.dim)
        p.setFont(font(8.5, font_weight(600), 1.5))
        p.drawText(QRectF(36 + tw + 10, 0, 220, h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, "MEMORY TELEMETRY")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            win = self.window()
            handle = win.windowHandle()
            if handle is not None:
                handle.startSystemMove()
        super().mousePressEvent(event)


class FooterBar(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(24)
        self.left_text = "TOTAL -- GB   ·   USED -- GB   ·   AVAILABLE -- GB"
        self.right_text = "LIVE  ·  1 s"

    def set_stats(self, total, used, avail):
        self.left_text = (f"TOTAL {fmt_gb(total)}   ·   USED {fmt_gb(used)}   ·   "
                          f"AVAILABLE {fmt_gb(avail)}")
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cy = h / 2.0

        p.setPen(C.muted)
        p.setFont(font(9.3, font_weight(550), 0.9))
        p.drawText(QRectF(4, 0, w * 0.75, h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, self.left_text)

        p.setPen(C.green)
        p.setFont(font(9.0, font_weight(650), 1.4))
        # glowing live dot
        dot = QPointF(w - 78, cy)
        halo = QRadialGradient(dot, 8)
        hc = QColor(C.green)
        hc.setAlpha(120)
        halo.setColorAt(0.0, hc)
        halo.setColorAt(1.0, QColor(C.green.red(), C.green.green(), C.green.blue(), 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(dot, 8, 8)
        p.setBrush(C.green)
        p.drawEllipse(dot, 2.4, 2.4)

        p.setPen(C.muted)
        p.setFont(font(9.0, font_weight(600), 1.3))
        p.drawText(QRectF(w - 68, 0, 64, h),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, self.right_text)

"""Design tokens for Aurora RAM."""

from PySide6.QtGui import QColor, QFont, QLinearGradient, QConicalGradient, QPainterPath
from PySide6.QtCore import Qt, QRectF, QPointF


class C:
    # backgrounds
    bg_top = QColor("#07090F")
    bg_bottom = QColor("#0B0E17")
    card_top = QColor(22, 27, 42, 205)
    card_bottom = QColor(13, 16, 27, 215)
    card_border_hi = QColor(255, 255, 255, 38)
    card_border_lo = QColor(255, 255, 255, 8)
    inner_hi = QColor(255, 255, 255, 16)

    # text
    text = QColor("#F3F6FF")
    text_soft = QColor("#C4CCE4")
    muted = QColor("#8892AD")
    dim = QColor("#5A6482")

    # accents
    cyan = QColor("#3EE1FF")
    teal = QColor("#4BE8C8")
    violet = QColor("#8E7CFF")
    magenta = QColor("#FF5CCB")
    amber = QColor("#FFB45A")
    rose = QColor("#FF5E7E")
    green = QColor("#55E8A5")

    track = QColor(255, 255, 255, 20)
    tick = QColor(255, 255, 255, 22)
    grid = QColor(255, 255, 255, 14)


def accent_pair(percent: float):
    """Return (start_color, end_color) that reflects the load level."""
    if percent >= 85:
        return C.rose, C.amber
    if percent >= 60:
        return C.amber, C.magenta
    return C.cyan, C.violet


def font(size: float, weight=QFont.Weight.Normal, spacing: float = 0.0,
         family: str = "Segoe UI Variable Text") -> QFont:
    f = QFont(family)
    f.setPixelSize(max(1, int(round(size))))
    f.setWeight(weight)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    if spacing:
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    return f


def display_font(size: float, weight=QFont.Weight.DemiBold, spacing: float = 0.0) -> QFont:
    # Tabular-friendly display face; falls back to Segoe UI on older Windows.
    return font(size, weight, spacing, "Segoe UI Variable Display")


def rounded_path(rect: QRectF, radius: float) -> QPainterPath:
    p = QPainterPath()
    p.addRoundedRect(rect, radius, radius)
    return p

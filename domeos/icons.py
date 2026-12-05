from __future__ import annotations

import hashlib
from functools import lru_cache

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QGuiApplication,
    QIcon,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtSvg import QSvgRenderer

from .config import asset_path

# 24x24 viewBox, stroke style icons
_ICONS: dict[str, str] = {
    "home": '<path d="M3.5 10.7 12 3.8l8.5 6.9v8.8a1.4 1.4 0 0 1-1.4 1.4h-4.6v-6.3h-5V21H4.9a1.4 1.4 0 0 1-1.4-1.4z"/>',
    "monitor": '<rect x="2.8" y="4" width="18.4" height="12.5" rx="2"/><path d="M9 20.5h6M12 16.5v4"/>',
    "grid": (
        '<rect x="3.2" y="3.2" width="7" height="7" rx="1.8"/>'
        '<rect x="13.8" y="3.2" width="7" height="7" rx="1.8"/>'
        '<rect x="3.2" y="13.8" width="7" height="7" rx="1.8"/>'
        '<rect x="13.8" y="13.8" width="7" height="7" rx="1.8"/>'
    ),
    "download": '<path d="M12 3.5v11.2m0 0 4.2-4.2M12 14.7 7.8 10.5"/><path d="M4.5 20.2h15"/>',
    "download-cloud": (
        '<path d="M7 18a4.5 4.5 0 0 1-.6-9A6 6 0 0 1 18 9.5a4.2 4.2 0 0 1 .5 8.5"/>'
        '<path d="M12 12v7m0 0 3-3m-3 3-3-3"/>'
    ),
    "list": '<path d="M9 6h11M9 12h11M9 18h11" stroke-width="1.7"/><path d="M4.2 6h.1M4.2 12h.1M4.2 18h.1" stroke-width="2.8"/>',
    "info": '<circle cx="12" cy="12" r="8.8"/><path d="M12 11v5.2M12 7.6v.2"/>',
    "search": '<circle cx="10.8" cy="10.8" r="7"/><path d="m16 16 4.4 4.4"/>',
    "folder": '<path d="M3 7.2A2.2 2.2 0 0 1 5.2 5h4l2 2.4h7.6A2.2 2.2 0 0 1 21 9.6v6.2a2.2 2.2 0 0 1-2.2 2.2H5.2A2.2 2.2 0 0 1 3 15.8z"/>',
    "external": '<path d="M14 4h6v6M20 4l-8.5 8.5"/><path d="M18 14.5v4A1.5 1.5 0 0 1 16.5 20h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6h4"/>',
    "pause": '<path d="M9 5v14M15 5v14" stroke-width="2.4"/>',
    "play": '<path d="M8.5 5.5v13l10-6.5z"/>',
    "close": '<path d="M6 6l12 12M18 6 6 18"/>',
    "refresh": '<path d="M20 12a8 8 0 1 1-2.4-5.7"/><path d="M20 4v4.5h-4.5"/>',
    "trash": (
        '<path d="M4.5 7h15M9.5 7V4.8h5V7M6.5 7l.8 12.2a1.6 1.6 0 0 0 1.6 1.5h6.2a1.6 1.6 0 0 0 1.6-1.5L17.5 7M10 11v6M14 11v6"/>'
    ),
    "check": '<path d="m4.5 12.5 5 5L20 6.5"/>',
    "bolt": '<path d="M13.2 2.5 4.8 13.2h6.1L9.6 21.5l8.6-11h-6.3z"/>',
    "shield": '<path d="M12 2.8 20 6v6c0 4.3-3 7.6-8 9.2-5-1.6-8-4.9-8-9.2V6z"/><path d="m8.7 12 2.2 2.2 4.4-4.4"/>',
    "chip": (
        '<rect x="6" y="6" width="12" height="12" rx="2"/>'
        '<path d="M9.5 2.8v3.2M14.5 2.8v3.2M9.5 18v3.2M14.5 18v3.2M2.8 9.5h3.2M2.8 14.5h3.2M18 9.5h3.2M18 14.5h3.2"/>'
    ),
    "sparkle": '<path d="M12 3.2 13.9 9.2 20 11.1l-6.1 1.9L12 19l-1.9-6L4 11.1l6.1-1.9z"/><path d="M18.8 3v3.4M17.1 4.7h3.4"/>',
    "windows": '<path d="M3.5 5.5 10.5 4.5v7H3.5zM12 4.2l8.5-1.2v8.5H12zM3.5 12.8h7v6.7l-7-1zM12 12.8h8.5v8.4L12 20z"/>',
    "terminal": '<rect x="2.8" y="4" width="18.4" height="16" rx="2.2"/><path d="m7 9 3 3-3 3M12.5 16h4.5"/>',
    "wrench": (
        '<path d="M14.7 6.1a4.2 4.2 0 0 0-5.4 5.4L3.8 17a2 2 0 1 0 2.8 2.8l5.5-5.5a4.2 4.2 0 0 0 5.4-5.4l-2.5 2.5-2.8-2.8z"/>'
    ),
    "arrow-right": '<path d="M4.5 12h14m0 0-5.2-5.2M18.5 12l-5.2 5.2"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "clock": '<circle cx="12" cy="12" r="8.6"/><path d="M12 7.3V12l3.2 2"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3.3 12h17.4M12 3a14 14 0 0 1 0 18a14 14 0 0 1 0-18"/>',
    "link": (
        '<path d="M10 13.8a3.8 3.8 0 0 0 5.4 0l2.9-2.9a3.8 3.8 0 0 0-5.4-5.4l-1.3 1.3"/>'
        '<path d="M14 10.2a3.8 3.8 0 0 0-5.4 0l-2.9 2.9a3.8 3.8 0 0 0 5.4 5.4l1.3-1.3"/>'
    ),
    "file": '<path d="M6 3h7l5 5v13H6z"/><path d="M13 3v5h5"/>',
    "package": '<path d="m12 2.8 8.5 4.7v9L12 21.2l-8.5-4.7v-9z"/><path d="m3.7 7.6 8.3 4.6 8.3-4.6M12 12.2v9"/>',
    "github": (
        '<path d="M9 20.5c-4.5 1.3-4.5-2.3-6.2-2.8M15 21.5v-3.2c0-.9.1-1.4-.5-2 2.7-.3 5.5-1.3 5.5-6a4.7 4.7 0 0 0-1.3-3.2 4.4 4.4 0 0 0-.1-3.3s-1-.3-3.4 1.3a11.7 11.7 0 0 0-6.2 0C6.6 3.5 5.6 3.8 5.6 3.8a4.4 4.4 0 0 0-.1 3.3A4.7 4.7 0 0 0 4.2 10c0 4.7 2.8 5.7 5.5 6-.4.4-.7 1-.7 1.8v3.7"/>'
    ),
    "bilibili": '<rect x="3" y="6.5" width="18" height="13" rx="3"/><path d="m7 3 3 3.5M17 3l-3 3.5M8.5 11.5v2.5M15.5 11.5v2.5"/>',
    "gauge": '<path d="M4 17a8 8 0 1 1 16 0"/><path d="m12 13 4.2-4.2"/><circle cx="12" cy="13" r="1.4"/>',
    "server": '<rect x="3" y="3.5" width="18" height="7" rx="2"/><rect x="3" y="13.5" width="18" height="7" rx="2"/><path d="M7 7h.1M7 17h.1"/>',
    "layers": '<path d="m12 3 9 4.7-9 4.7-9-4.7z"/><path d="m3 12 9 4.7 9-4.7M3 16.3l9 4.7 9-4.7"/>',
    "settings": (
        '<circle cx="12" cy="12" r="3"/>'
        '<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.6V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.6 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.6-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.6-1.1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.6V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1.1 1.6 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.6 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.6 1z"/>'
    ),
    "disk": '<rect x="3" y="4" width="18" height="16" rx="2.2"/><path d="M7 4v6h10V4M7 16h10"/>',
    "copy": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/>',
    "alert": '<circle cx="12" cy="12" r="8.8"/><path d="M12 7.5v5.2M12 16.4v.2"/>',
    "inbox": '<path d="M3.5 12.5h4.8l1.4 2.4h4.6l1.4-2.4h4.8"/><path d="M5.2 4.5h13.6l2.2 8v5.8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-5.8z"/>',
}

_MEM: dict[tuple[str, int, str, int], QPixmap] = {}
_NAV_MEM: dict[tuple[str, int], QIcon] = {}
_LETTER_MEM: dict[tuple[str, int], QPixmap] = {}
_BADGE_MEM: dict[tuple[str, int], QPixmap] = {}

_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
    'stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
    'stroke-linejoin="round">{body}</svg>'
)


def _dpr() -> float:
    screen = QGuiApplication.primaryScreen()
    return max(1.0, screen.devicePixelRatio() if screen else 1.0)


def pixmap(name: str, size: int = 20, color: str = "#0F172A", width: float = 1.8) -> QPixmap:
    """按主题色渲染 SVG 图标，带缓存。"""
    key = (name, int(size), color, int(width * 10))
    cached = _MEM.get(key)
    if cached is not None:
        return cached
    body = _ICONS.get(name, _ICONS["file"])
    svg = _SVG.format(color=color, width=width, body=body)
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    dpr = _dpr()
    px = max(1, int(round(size * dpr)))
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    renderer.render(painter, QRectF(0, 0, px, px))
    painter.end()
    pm.setDevicePixelRatio(dpr)
    _MEM[key] = pm
    return pm


def icon(name: str, size: int = 20, color: str = "#0F172A", width: float = 1.8) -> QIcon:
    return QIcon(pixmap(name, size, color, width))


def nav_icon(name: str, size: int = 19) -> QIcon:
    """导航图标：未选中灰色、选中白色。"""
    key = (name, size)
    cached = _NAV_MEM.get(key)
    if cached is not None:
        return cached
    result = QIcon()
    result.addPixmap(pixmap(name, size, "#94A3B8"), QIcon.Mode.Normal, QIcon.State.Off)
    result.addPixmap(pixmap(name, size, "#FFFFFF"), QIcon.Mode.Normal, QIcon.State.On)
    _NAV_MEM[key] = result
    return result


@lru_cache(maxsize=1)
def brand_pixmap(size: int = 40) -> QPixmap:
    source = QPixmap(str(asset_path("app_icon.png")))
    if source.isNull():
        source = QPixmap(str(asset_path("app_icon.ico")))
    pixmap = source.scaled(
        size * 2,
        size * 2,
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    pixmap.setDevicePixelRatio(2.0)
    return pixmap


_AVATAR_COLORS = [
    ("#DBEAFE", "#1D4ED8"),
    ("#DCFCE7", "#15803D"),
    ("#FEF3C7", "#B45309"),
    ("#FCE7F3", "#BE185D"),
    ("#EDE9FE", "#6D28D9"),
    ("#CFFAFE", "#0E7490"),
    ("#FFE4E6", "#BE123C"),
    ("#E2E8F0", "#334155"),
]


def _hex_to_color(value: str) -> QColor:
    return QColor(value)


def letter_pixmap(text: str, size: int = 44) -> QPixmap:
    """软件图标的占位字母头像。"""
    text = (text or "?").strip()
    key = (text, int(size))
    cached = _LETTER_MEM.get(key)
    if cached is not None:
        return cached
    letter = text[0].upper() if text else "?"
    digest = hashlib.md5(text.encode("utf-8")).digest()[0]
    bg, fg = _AVATAR_COLORS[digest % len(_AVATAR_COLORS)]
    dpr = _dpr()
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, px, px), px * 0.22, px * 0.22)
    painter.fillPath(path, _hex_to_color(bg))
    font = QFont()
    font.setPixelSize(int(px * 0.42))
    font.setWeight(QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(_hex_to_color(fg))
    painter.drawText(QRectF(0, 0, px, px), Qt.AlignmentFlag.AlignCenter, letter)
    painter.end()
    pm.setDevicePixelRatio(dpr)
    _LETTER_MEM[key] = pm
    return pm


_FILE_COLORS = {
    "ISO": "#0EA5E9",
    "EXE": "#2563EB",
    "MSI": "#7C3AED",
    "ZIP": "#F59E0B",
    "RAR": "#F97316",
    "7Z": "#0F766E",
    "PDF": "#DC2626",
    "APK": "#22C55E",
}


def file_badge_pixmap(ext: str, size: int = 44) -> QPixmap:
    ext = (ext or "FILE").upper()[:4]
    key = (ext, int(size))
    cached = _BADGE_MEM.get(key)
    if cached is not None:
        return cached
    color = _FILE_COLORS.get(ext, "#64748B")
    dpr = _dpr()
    px = int(size * dpr)
    pm = QPixmap(px, px)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, px, px), px * 0.22, px * 0.22)
    painter.fillPath(path, QColor(color))
    font = QFont()
    font.setPixelSize(max(10, int(px * 0.27)))
    font.setWeight(QFont.Weight.Bold)
    painter.setFont(font)
    painter.setPen(QColor("#FFFFFF"))
    painter.drawText(QRectF(0, 0, px, px), Qt.AlignmentFlag.AlignCenter, ext)
    painter.end()
    pm.setDevicePixelRatio(dpr)
    _BADGE_MEM[key] = pm
    return pm

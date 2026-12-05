from __future__ import annotations

from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

C = {
    "accent": "#2563EB",
    "accent_hover": "#1D4ED8",
    "accent_soft": "#EFF6FF",
    "accent_soft_2": "#DBEAFE",
    "bg": "#F4F7FC",
    "surface": "#FFFFFF",
    "sidebar": "#0B1220",
    "sidebar_hover": "#16213A",
    "sidebar_text": "#94A3B8",
    "sidebar_text_active": "#FFFFFF",
    "text": "#0F172A",
    "text_secondary": "#475569",
    "muted": "#94A3B8",
    "border": "#E4EBF5",
    "border_strong": "#CBD8EA",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "hero_from": "#2F7CF6",
    "hero_to": "#1D4ED8",
}


def pick_font() -> str:
    available = set(QFontDatabase.families())
    for name in (
        "Microsoft YaHei UI",
        "Microsoft YaHei",
        "PingFang SC",
        "Noto Sans CJK SC",
        "Noto Sans CJK JP",
        "WenQuanYi Micro Hei",
        "Source Han Sans SC",
    ):
        if name in available:
            return name
    return QApplication.font().family()


def apply_theme(app: QApplication) -> None:
    family = pick_font()
    font = QFont(family)
    font.setPointSize(10)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(font)
    app.setStyleSheet(QSS)


QSS = """
* { outline: 0; }

QWidget {
    color: #0F172A;
    selection-background-color: #DBEAFE;
    selection-color: #1E3A8A;
}

QMainWindow, QWidget#ContentArea {
    background: #F4F7FC;
}

QWidget#PageRoot, QWidget#ScrollHost, QScrollArea, QScrollArea > QWidget > QWidget {
    background: transparent;
    border: none;
}

/* ---------- Sidebar ---------- */
QWidget#Sidebar {
    background: #0B1220;
    border: none;
}

QLabel#BrandName {
    color: #FFFFFF;
    font-size: 16px;
    font-weight: 700;
}

QLabel#BrandSub {
    color: #7C8BA5;
    font-size: 10px;
    letter-spacing: 1px;
}

QLabel#SidebarSection {
    color: #5B6B85;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
    padding-left: 14px;
}

QPushButton#NavButton {
    color: #94A3B8;
    background: transparent;
    border: none;
    border-radius: 10px;
    text-align: left;
    padding-left: 14px;
    font-size: 13.5px;
    min-height: 42px;
}

QPushButton#NavButton:hover {
    background: #16213A;
    color: #E2E8F0;
}

QPushButton#NavButton:checked {
    background: #1D4ED8;
    color: #FFFFFF;
    font-weight: 600;
}

QLabel#NavBadge {
    background: #38BDF8;
    color: #082F49;
    border-radius: 9px;
    font-size: 9px;
    font-weight: 700;
    padding: 0 5px;
    min-width: 18px;
    min-height: 18px;
}

QFrame#SidebarFooter {
    background: #111B2E;
    border: 1px solid #1C2941;
    border-radius: 12px;
}

QLabel#SidebarFooterTitle { color: #CBD5E1; font-size: 11px; font-weight: 600; }
QLabel#SidebarFooterSub { color: #64748B; font-size: 9.5px; }

/* ---------- Page header ---------- */
QLabel#PageTitle {
    color: #0F172A;
    font-size: 24px;
    font-weight: 700;
}

QLabel#PageSubtitle {
    color: #7C8BA1;
    font-size: 12px;
}

QLabel#SectionTitle {
    color: #0F172A;
    font-size: 15px;
    font-weight: 700;
}

QLabel#SectionHint {
    color: #94A3B8;
    font-size: 11px;
}

QLabel#Muted { color: #94A3B8; font-size: 11px; }
QLabel#Secondary { color: #64748B; font-size: 12px; }

/* ---------- Cards ---------- */
QFrame#Card {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 14px;
}

QFrame#SoftCard {
    background: #F8FAFF;
    border: 1px solid #E4EBF5;
    border-radius: 14px;
}

QFrame#StatCard {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 14px;
}

QLabel#StatValue { color: #0F172A; font-size: 21px; font-weight: 700; }
QLabel#StatLabel { color: #7C8BA1; font-size: 11px; }

QFrame#QuickCard {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 14px;
}

QFrame#QuickCard:hover {
    background: #F8FBFF;
    border: 1px solid #BFD5F8;
}

QFrame#AppTile {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 12px;
}

QFrame#AppTile:hover {
    background: #FAFCFF;
    border-color: #C7D9F5;
}

QFrame#SystemCard {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 14px;
}

QFrame#SystemCard:hover {
    border-color: #B9CEF2;
    background: #FCFDFF;
}

QLabel#QuickTitle { color: #0F172A; font-size: 13.5px; font-weight: 600; }
QLabel#QuickDesc { color: #8A98AD; font-size: 11px; }

QFrame#HeroCard {
    border: none;
    border-radius: 18px;
}

QLabel#HeroTag {
    color: #DBEAFE;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1px;
}

QLabel#HeroTitle {
    color: #FFFFFF;
    font-size: 27px;
    font-weight: 700;
}

QLabel#HeroSub {
    color: #C7DBFF;
    font-size: 12px;
}

/* ---------- Buttons ---------- */
QPushButton#PrimaryButton {
    background: #2563EB;
    color: #FFFFFF;
    border: none;
    border-radius: 9px;
    padding: 0 16px;
    font-size: 12px;
    font-weight: 600;
    min-height: 36px;
}

QPushButton#PrimaryButton:hover { background: #1D4ED8; }
QPushButton#PrimaryButton:pressed { background: #1E40AF; }
QPushButton#PrimaryButton:disabled { background: #BFD3F8; color: #F1F5FF; }

QPushButton#GhostButton {
    background: #FFFFFF;
    color: #334155;
    border: 1px solid #DCE5F2;
    border-radius: 9px;
    padding: 0 15px;
    font-size: 12px;
    font-weight: 500;
    min-height: 36px;
}

QPushButton#GhostButton:hover { background: #F8FAFC; border-color: #C4D2E6; }
QPushButton#GhostButton:pressed { background: #F1F5F9; }
QPushButton#GhostButton:disabled { color: #B6C2D4; border-color: #EDF2F9; background: #FFFFFF; }

QPushButton#SoftButton {
    background: #EFF6FF;
    color: #2563EB;
    border: none;
    border-radius: 8px;
    padding: 0 13px;
    font-size: 11.5px;
    font-weight: 600;
    min-height: 32px;
}

QPushButton#SoftButton:hover { background: #DBEAFE; }

QPushButton#DangerButton {
    background: transparent;
    color: #EF4444;
    border: 1px solid #FECACA;
    border-radius: 8px;
    padding: 0 13px;
    font-size: 11.5px;
    min-height: 32px;
}

QPushButton#DangerButton:hover { background: #FEF2F2; }

QPushButton#IconButton {
    background: transparent;
    border: 1px solid #E4EBF5;
    border-radius: 8px;
    min-width: 32px;
    min-height: 32px;
}

QPushButton#IconButton:hover { background: #F1F5FB; border-color: #CAD8EC; }

QPushButton#LinkButton {
    background: transparent;
    color: #2563EB;
    border: none;
    padding: 0;
    font-size: 11.5px;
    font-weight: 500;
    text-align: left;
}

QPushButton#LinkButton:hover { color: #1D4ED8; text-decoration: underline; }

QPushButton#HeroPrimary {
    background: #FFFFFF;
    color: #1D4ED8;
    border: none;
    border-radius: 9px;
    padding: 0 18px;
    font-size: 12px;
    font-weight: 700;
    min-height: 38px;
}

QPushButton#HeroPrimary:hover { background: #EFF6FF; }

QPushButton#HeroGhost {
    background: rgba(255, 255, 255, 0.12);
    color: #FFFFFF;
    border: 1px solid rgba(255, 255, 255, 0.45);
    border-radius: 9px;
    padding: 0 18px;
    font-size: 12px;
    font-weight: 600;
    min-height: 38px;
}

QPushButton#HeroGhost:hover { background: rgba(255, 255, 255, 0.22); }

/* ---------- Segmented / chips ---------- */
QPushButton#Segment {
    background: transparent;
    color: #64748B;
    border: none;
    border-radius: 8px;
    padding: 0 16px;
    font-size: 12px;
    font-weight: 500;
    min-height: 32px;
}

QPushButton#Segment:hover { color: #1D4ED8; }

QPushButton#Segment:checked {
    background: #FFFFFF;
    color: #1D4ED8;
    font-weight: 700;
}

QFrame#SegmentHost {
    background: #E9EFF9;
    border: none;
    border-radius: 10px;
}

QPushButton#Chip {
    background: #FFFFFF;
    color: #5B6B85;
    border: 1px solid #E4EBF5;
    border-radius: 15px;
    padding: 0 14px;
    font-size: 11.5px;
    min-height: 30px;
}

QPushButton#Chip:hover { border-color: #BFD5F8; color: #2563EB; }

QPushButton#Chip:checked {
    background: #2563EB;
    border-color: #2563EB;
    color: #FFFFFF;
    font-weight: 600;
}

QPushButton#CategoryButton {
    background: transparent;
    color: #5B6B85;
    border: none;
    border-radius: 8px;
    text-align: left;
    padding-left: 12px;
    padding-right: 8px;
    font-size: 12px;
    min-height: 34px;
}

QPushButton#CategoryButton:hover { background: #F4F8FF; color: #2563EB; }

QPushButton#CategoryButton:checked {
    background: #EFF6FF;
    color: #1D4ED8;
    font-weight: 600;
}

/* ---------- Inputs ---------- */
QLineEdit#SearchBox {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 10px;
    padding-left: 34px;
    padding-right: 12px;
    font-size: 12px;
    min-height: 38px;
    color: #0F172A;
}

QLineEdit#SearchBox:focus { border-color: #93B4F8; }
QLineEdit#SearchBox::placeholder { color: #A6B2C4; }

QMenu {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 9px;
    padding: 6px;
}

QMenu::item {
    padding: 7px 26px 7px 14px;
    border-radius: 6px;
    font-size: 12px;
    color: #334155;
}

QMenu::item:selected { background: #EFF6FF; color: #1D4ED8; }

QToolTip {
    background: #0F172A;
    color: #E2E8F0;
    border: none;
    padding: 5px 8px;
    font-size: 11px;
}

/* ---------- Scrollbars ---------- */
QScrollBar:vertical {
    background: transparent;
    width: 9px;
    margin: 2px 1px;
}

QScrollBar::handle:vertical {
    background: #C7D3E4;
    border-radius: 3px;
    min-height: 36px;
}

QScrollBar::handle:vertical:hover { background: #9FB1C9; }

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QScrollBar:horizontal {
    background: transparent;
    height: 9px;
    margin: 1px 2px;
}

QScrollBar::handle:horizontal {
    background: #C7D3E4;
    border-radius: 3px;
    min-width: 36px;
}

QScrollBar::handle:horizontal:hover { background: #9FB1C9; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }

QListView {
    background: transparent;
    border: none;
}

/* ---------- Download rows ---------- */
QFrame#TaskCard {
    background: #FFFFFF;
    border: 1px solid #E4EBF5;
    border-radius: 13px;
}

QFrame#TaskCard:hover { border-color: #CFDDF2; }

QLabel#TaskName { color: #0F172A; font-size: 13px; font-weight: 600; }
QLabel#TaskMeta { color: #8B99AE; font-size: 11px; }
QLabel#TaskError { color: #DC2626; font-size: 10.5px; }

QProgressBar#TaskProgress {
    background: #EAF0F9;
    border: none;
    border-radius: 3px;
    max-height: 6px;
    min-height: 6px;
    text-align: center;
}

QProgressBar#TaskProgress::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3B82F6, stop:1 #2563EB);
    border-radius: 3px;
}

QProgressBar#TaskProgress[done="true"]::chunk {
    background: #10B981;
}

QLabel#Toast {
    background: #0F172A;
    color: #F8FAFC;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 12px;
}
"""

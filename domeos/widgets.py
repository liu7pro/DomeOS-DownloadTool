from __future__ import annotations

from PySide6.QtCore import QEvent, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .theme import C


class Card(QFrame):
    def __init__(self, parent: QWidget | None = None, soft: bool = False) -> None:
        super().__init__(parent)
        self.setObjectName("SoftCard" if soft else "Card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(4)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("PageTitle")
        text_box.addWidget(self.title_label)
        if subtitle:
            self.subtitle_label = QLabel(subtitle)
            self.subtitle_label.setObjectName("PageSubtitle")
            text_box.addWidget(self.subtitle_label)
        layout.addLayout(text_box)
        layout.addStretch(1)
        self.actions = QHBoxLayout()
        self.actions.setSpacing(8)
        layout.addLayout(self.actions)

    def add_action(self, widget: QWidget) -> None:
        self.actions.addWidget(widget)


class SectionHeader(QWidget):
    def __init__(
        self, title: str, hint: str = "", parent: QWidget | None = None
    ) -> None:
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        label = QLabel(title)
        label.setObjectName("SectionTitle")
        layout.addWidget(label)
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("SectionHint")
            layout.addWidget(hint_label)
        layout.addStretch(1)


class SearchBox(QLineEdit):
    def __init__(self, placeholder: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SearchBox")
        self.setPlaceholderText(placeholder)
        self.setClearButtonEnabled(True)
        self.addAction(icons.icon("search", 16, "#94A3B8"), QLineEdit.ActionPosition.LeadingPosition)
        self.setMinimumWidth(220)


class SegmentedControl(QFrame):
    current_changed = Signal(int)

    def __init__(self, labels: list[str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SegmentHost")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(2)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: list[QPushButton] = []
        for index, label in enumerate(labels):
            button = QPushButton(label)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            self.group.addButton(button, index)
            layout.addWidget(button)
            self.buttons.append(button)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self._on_clicked)

    def _on_clicked(self, index: int) -> None:
        self.current_changed.emit(index)

    def set_current(self, index: int) -> None:
        if 0 <= index < len(self.buttons):
            self.buttons[index].setChecked(True)
            self.current_changed.emit(index)

    def current(self) -> int:
        for index, button in enumerate(self.buttons):
            if button.isChecked():
                return index
        return 0


class Chip(QPushButton):
    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setObjectName("Chip")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class IconBox(QWidget):
    """圆角底色 + 居中 SVG 图标。"""

    def __init__(
        self,
        icon_name: str,
        size: int = 40,
        fg: str = "#2563EB",
        bg: str = "#EFF6FF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._icon_name = icon_name
        self._fg = fg
        self._bg = bg
        self._radius = max(8, int(size * 0.3))
        self.setFixedSize(size, size)

    def set_icon(self, name: str, fg: str | None = None, bg: str | None = None) -> None:
        self._icon_name = name
        if fg:
            self._fg = fg
        if bg:
            self._bg = bg
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        painter.fillPath(path, QColor(self._bg))
        icon_size = max(14, int(min(self.width(), self.height()) * 0.48))
        pixmap = icons.pixmap(self._icon_name, icon_size, self._fg)
        target = QRectF(
            (self.width() - icon_size) / 2,
            (self.height() - icon_size) / 2,
            icon_size,
            icon_size,
        )
        painter.drawPixmap(target, pixmap, QRectF(pixmap.rect()))
        painter.end()


class AvatarBox(QWidget):
    """软件图标 / 字母头像 / 文件类型徽标。"""

    def __init__(
        self,
        size: int = 44,
        radius: int = 12,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._size = size
        self._radius = radius
        self._pixmap: QPixmap | None = None
        self._letter = "?"
        self._icon_name = ""
        self._bg = "#EFF6FF"
        self._fg = "#2563EB"
        self.setFixedSize(size, size)

    def set_letter(self, text: str) -> None:
        self._letter = (text or "?").strip()[:1].upper() or "?"
        self._pixmap = None
        self._icon_name = ""
        self.update()

    def set_icon(self, name: str, fg: str = "#2563EB", bg: str = "#EFF6FF") -> None:
        self._icon_name = name
        self._fg = fg
        self._bg = bg
        self._pixmap = None
        self.update()

    def set_pixmap(self, pixmap: QPixmap | None) -> None:
        self._pixmap = pixmap if pixmap and not pixmap.isNull() else None
        self.update()

    def has_pixmap(self) -> bool:
        return self._pixmap is not None

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(rect, self._radius, self._radius)
        if self._pixmap is not None:
            painter.setClipPath(path)
            painter.drawPixmap(rect, self._pixmap, QRectF(self._pixmap.rect()))
        else:
            painter.fillPath(path, QColor(self._bg))
            if self._icon_name:
                size = int(self.width() * 0.5)
                pixmap = icons.pixmap(self._icon_name, size, self._fg)
                target = QRectF(
                    (self.width() - size) / 2,
                    (self.height() - size) / 2,
                    size,
                    size,
                )
                painter.drawPixmap(target, pixmap, QRectF(pixmap.rect()))
            else:
                font = QFont()
                font.setPixelSize(int(self.width() * 0.4))
                font.setWeight(QFont.Weight.DemiBold)
                painter.setFont(font)
                painter.setPen(QColor(self._fg))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._letter)
        painter.end()


class StatCard(QFrame):
    def __init__(
        self,
        icon_name: str,
        value: str,
        label: str,
        fg: str = "#2563EB",
        bg: str = "#EFF6FF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("StatCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)
        self.icon_box = IconBox(icon_name, 38, fg, bg)
        layout.addWidget(self.icon_box)
        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(1)
        value_label = QLabel(value)
        value_label.setObjectName("StatValue")
        self.value_label = value_label
        text_box.addWidget(value_label)
        label_widget = QLabel(label)
        label_widget.setObjectName("StatLabel")
        text_box.addWidget(label_widget)
        layout.addLayout(text_box)
        self.setMinimumHeight(70)


class QuickCard(QFrame):
    clicked = Signal()

    def __init__(
        self,
        icon_name: str,
        title: str,
        description: str,
        fg: str = "#2563EB",
        bg: str = "#EFF6FF",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("QuickCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 14, 14)
        layout.setSpacing(12)
        layout.addWidget(IconBox(icon_name, 40, fg, bg))
        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(3)
        title_label = QLabel(title)
        title_label.setObjectName("QuickTitle")
        desc_label = QLabel(description)
        desc_label.setObjectName("QuickDesc")
        text_box.addWidget(title_label)
        text_box.addWidget(desc_label)
        layout.addLayout(text_box)
        layout.addStretch(1)
        arrow = QLabel()
        arrow.setPixmap(icons.pixmap("arrow-right", 16, "#B6C2D4"))
        layout.addWidget(arrow)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class EmptyState(QWidget):
    def __init__(
        self,
        title: str,
        subtitle: str = "",
        icon_name: str = "inbox",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 48, 24, 48)
        layout.setSpacing(10)
        layout.addStretch(1)
        icon_box = IconBox(icon_name, 60, "#94A3B8", "#F1F5FB")
        layout.addWidget(icon_box, 0, Qt.AlignmentFlag.AlignHCenter)
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #475569;")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("Muted")
            sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(sub)
        layout.addStretch(1)


class Toast(QLabel):
    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self.setObjectName("Toast")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hide()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        parent.installEventFilter(self)

    def eventFilter(self, watched, event) -> bool:  # noqa: N802
        if watched is self.parentWidget() and event.type() == QEvent.Type.Resize and self.isVisible():
            self._reposition()
        return super().eventFilter(watched, event)

    def show_message(self, text: str, duration: int = 2400) -> None:
        self.setText(text)
        self.adjustSize()
        self._reposition()
        self.show()
        self.raise_()
        self._timer.start(duration)

    def _reposition(self) -> None:
        parent = self.parentWidget()
        if not parent:
            return
        x = max(16, (parent.width() - self.width()) // 2)
        y = max(16, parent.height() - self.height() - 28)
        self.move(x, y)


def make_button(
    text: str,
    kind: str = "primary",
    icon_name: str = "",
    icon_color: str = "",
) -> QPushButton:
    button = QPushButton(text)
    object_names = {
        "primary": "PrimaryButton",
        "ghost": "GhostButton",
        "soft": "SoftButton",
        "danger": "DangerButton",
        "link": "LinkButton",
    }
    button.setObjectName(object_names.get(kind, "GhostButton"))
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    if icon_name:
        default_color = "#FFFFFF" if kind == "primary" else C["accent"]
        button.setIcon(icons.icon(icon_name, 15, icon_color or default_color))
        button.setIconSize(QSize(15, 15))
    return button


def make_icon_button(icon_name: str, tooltip: str, color: str = "#475569") -> QPushButton:
    button = QPushButton()
    button.setObjectName("IconButton")
    button.setIcon(icons.icon(icon_name, 16, color))
    button.setIconSize(QSize(16, 16))
    button.setFixedSize(32, 32)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setToolTip(tooltip)
    return button


class ElidedLabel(QLabel):
    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._full_text = text
        self.setText(text)
        self.setWordWrap(False)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def set_full_text(self, text: str) -> None:
        self._full_text = text
        self._refresh()

    def full_text(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self._refresh()

    def _refresh(self) -> None:
        width = max(0, self.width() - 2)
        self.setText(self.fontMetrics().elidedText(self._full_text, Qt.TextElideMode.ElideRight, width))

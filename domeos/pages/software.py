from __future__ import annotations

from PySide6.QtCore import (
    QAbstractListModel,
    QModelIndex,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListView,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QStyle,
    QStyledItemDelegate,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..data import Catalog, Item, software_catalogs
from ..iconloader import IconLoader
from ..widgets import (
    Card,
    EmptyState,
    PageHeader,
    SearchBox,
    SegmentedControl,
    make_button,
)

CELL_HEIGHT = 138
CARD_MARGIN = 6


def download_button_rect(card_rect: QRect) -> QRect:
    width, height = 72, 28
    return QRect(
        card_rect.right() - 16 - width,
        card_rect.bottom() - 15 - height,
        width,
        height,
    )


class SoftwareModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.items: list[Item] = []

    def set_items(self, items: list[Item]) -> None:
        self.beginResetModel()
        self.items = items
        self.endResetModel()

    def rowCount(self, parent: QModelIndex = QModelIndex()) -> int:  # noqa: N802
        if parent.isValid():
            return 0
        return len(self.items)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self.items)):
            return None
        item = self.items[index.row()]
        if role == Qt.ItemDataRole.UserRole:
            return item
        if role == Qt.ItemDataRole.DisplayRole:
            return item.name
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{item.name}\n{item.size}\n点击卡片打开官方页面，点击「下载」使用内置下载器"
        return None


class SoftwareDelegate(QStyledItemDelegate):
    def __init__(self, loader: IconLoader, parent=None) -> None:
        super().__init__(parent)
        self.loader = loader
        self.card_width = 248

    def sizeHint(self, option, index) -> QSize:  # noqa: N802
        return QSize(self.card_width, CELL_HEIGHT)

    def paint(self, painter: QPainter, option, index: QModelIndex) -> None:
        item: Item = index.data(Qt.ItemDataRole.UserRole)
        if item is None:
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        card = QRectF(option.rect.adjusted(CARD_MARGIN, CARD_MARGIN, -CARD_MARGIN, -CARD_MARGIN))
        hovered = bool(option.state & QStyle.StateFlag.State_MouseOver)
        path = QPainterPath()
        path.addRoundedRect(card, 12, 12)
        painter.fillPath(path, QColor("#FBFDFF" if hovered else "#FFFFFF"))
        painter.setPen(QColor("#B9CEF2" if hovered else "#E4EBF5"))
        painter.drawPath(path)

        icon_rect = QRectF(card.x() + 16, card.y() + 18, 46, 46)
        pixmap = self.loader.pixmap(item.icon) if item.icon else None
        if pixmap is None:
            pixmap = icons.letter_pixmap(item.name, 46)
        icon_path = QPainterPath()
        icon_path.addRoundedRect(icon_rect, 11, 11)
        painter.save()
        painter.setClipPath(icon_path)
        painter.drawPixmap(icon_rect, pixmap, QRectF(pixmap.rect()))
        painter.restore()

        text_x = icon_rect.right() + 13
        name_width = card.right() - 14 - text_x
        name_font = QFont(option.font)
        name_font.setPixelSize(13)
        name_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(name_font)
        painter.setPen(QColor("#0F172A"))
        metrics = QFontMetrics(name_font)
        name = metrics.elidedText(item.name, Qt.TextElideMode.ElideRight, int(name_width))
        painter.drawText(
            QRectF(text_x, card.y() + 17, name_width, 20),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            name,
        )

        meta_font = QFont(option.font)
        meta_font.setPixelSize(10)
        painter.setFont(meta_font)
        painter.setPen(QColor("#94A3B8"))
        painter.drawText(
            QRectF(text_x, card.y() + 38, name_width, 16),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            item.source,
        )

        button = QRectF(download_button_rect(QRect(card.toRect())))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#DBEAFE" if hovered else "#EFF6FF"))
        painter.drawRoundedRect(button, 8, 8)
        icon_size = 13
        download_icon = icons.pixmap("download", icon_size, "#2563EB", 2.0)
        painter.drawPixmap(
            QRectF(button.x() + 10, button.y() + (button.height() - icon_size) / 2, icon_size, icon_size),
            download_icon,
            QRectF(download_icon.rect()),
        )
        button_font = QFont(option.font)
        button_font.setPixelSize(11)
        button_font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(button_font)
        painter.setPen(QColor("#2563EB"))
        painter.drawText(
            QRectF(button.x() + 27, button.y(), button.width() - 30, button.height()),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            "下载",
        )

        size_font = QFont(option.font)
        size_font.setPixelSize(10)
        painter.setFont(size_font)
        painter.setPen(QColor("#94A3B8"))
        size_text = QFontMetrics(size_font).elidedText(
            item.size or "官方下载", Qt.TextElideMode.ElideRight, int(button.left() - card.x() - 28)
        )
        painter.drawText(
            QRectF(card.x() + 16, button.y(), button.left() - card.x() - 26, button.height()),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            size_text,
        )
        painter.restore()


class SoftwareView(QListView):
    download_clicked = Signal(object)
    open_clicked = Signal(object)
    resized = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("SoftwareView")
        self.setViewMode(QListView.ViewMode.IconMode)
        self.setResizeMode(QListView.ResizeMode.Adjust)
        self.setMovement(QListView.Movement.Static)
        self.setFlow(QListView.Flow.LeftToRight)
        self.setWrapping(True)
        self.setUniformItemSizes(True)
        self.setLayoutMode(QListView.LayoutMode.Batched)
        self.setBatchSize(40)
        self.setSpacing(0)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.setMouseTracking(True)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        self._press_pos = None
        self._press_index = QModelIndex()
        self.customContextMenuRequested.connect(self._show_menu)

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        self.resized.emit()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self._press_index = self.indexAt(self._press_pos)
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._press_pos is not None
            and self._press_index.isValid()
        ):
            pos = event.position().toPoint()
            if (pos - self._press_pos).manhattanLength() <= 6:
                index = self.indexAt(pos)
                if index.isValid():
                    item = index.data(Qt.ItemDataRole.UserRole)
                    card = QRect(self.visualRect(index)).adjusted(
                        CARD_MARGIN, CARD_MARGIN, -CARD_MARGIN, -CARD_MARGIN
                    )
                    if download_button_rect(card).contains(pos):
                        self.download_clicked.emit(item)
                    else:
                        self.open_clicked.emit(item)
        self._press_pos = None
        self._press_index = QModelIndex()
        super().mouseReleaseEvent(event)

    def _show_menu(self, pos) -> None:
        index = self.indexAt(pos)
        if not index.isValid():
            return
        item: Item = index.data(Qt.ItemDataRole.UserRole)
        menu = QMenu(self)
        download_action = menu.addAction("内置下载")
        open_action = menu.addAction("打开官方页面")
        menu.addSeparator()
        copy_action = menu.addAction("复制下载链接")
        chosen = menu.exec(self.viewport().mapToGlobal(pos))
        if chosen == download_action:
            self.download_clicked.emit(item)
        elif chosen == open_action:
            self.open_clicked.emit(item)
        elif chosen == copy_action:
            QApplication.clipboard().setText(item.url)


class SoftwarePage(QWidget):
    download_requested = Signal(object)
    open_page_requested = Signal(object)

    def __init__(self, loader: IconLoader, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageRoot")
        self.loader = loader
        self.catalogs = software_catalogs()
        self.source_key = "360"
        self.category_key = "all"
        self._category_buttons: list = []
        self._count = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        root.addWidget(PageHeader("软件宝库", "精选 2,000+ 款软件 · 官方下载地址 · 内置高速下载"))

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)
        self.source_segment = SegmentedControl(["360 软件宝库", "火绒软件商店"])
        self.source_segment.current_changed.connect(self._on_source_changed)
        toolbar.addWidget(self.source_segment)
        toolbar.addStretch(1)
        self.search = SearchBox("搜索软件名称")
        self.search.setFixedWidth(300)
        toolbar.addWidget(self.search)
        root.addLayout(toolbar)

        body = QHBoxLayout()
        body.setSpacing(14)

        self.rail = Card()
        self.rail.setFixedWidth(198)
        rail_layout = QVBoxLayout(self.rail)
        rail_layout.setContentsMargins(10, 12, 10, 10)
        rail_layout.setSpacing(8)
        rail_title = QLabel("软件分类")
        rail_title.setObjectName("SectionHint")
        rail_title.setContentsMargins(10, 0, 0, 0)
        rail_layout.addWidget(rail_title)
        self.category_scroll = QScrollArea()
        self.category_scroll.setWidgetResizable(True)
        self.category_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.category_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.category_host = QWidget()
        self.category_layout = QVBoxLayout(self.category_host)
        self.category_layout.setContentsMargins(0, 0, 4, 0)
        self.category_layout.setSpacing(2)
        self.category_scroll.setWidget(self.category_host)
        rail_layout.addWidget(self.category_scroll, 1)
        body.addWidget(self.rail)

        right = QVBoxLayout()
        right.setSpacing(10)
        count_row = QHBoxLayout()
        self.count_label = QLabel("")
        self.count_label.setObjectName("Muted")
        count_row.addWidget(self.count_label)
        count_row.addStretch(1)
        hint = QLabel("点击卡片打开官网 · 点击「下载」使用内置下载器")
        hint.setObjectName("Muted")
        count_row.addWidget(hint)
        right.addLayout(count_row)

        self.view = SoftwareView()
        self.model = SoftwareModel()
        self.delegate = SoftwareDelegate(self.loader, self.view)
        self.view.setModel(self.model)
        self.view.setItemDelegate(self.delegate)

        self.empty = EmptyState(
            "没有找到相关软件", "换个关键词，或切换软件源后再试", "search"
        )
        self.stack = QStackedWidget()
        self.stack.addWidget(self.view)
        self.stack.addWidget(self.empty)
        right.addWidget(self.stack, 1)
        body.addLayout(right, 1)
        root.addLayout(body, 1)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(180)
        self._search_timer.timeout.connect(self._apply_filter)
        self.search.textChanged.connect(lambda _: self._search_timer.start())

        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.setInterval(90)
        self._resize_timer.timeout.connect(self._update_grid_size)
        self.view.resized.connect(self._resize_timer.start)

        self._icon_timer = QTimer(self)
        self._icon_timer.setSingleShot(True)
        self._icon_timer.setInterval(120)
        self._icon_timer.timeout.connect(self.view.viewport().update)
        self.loader.icon_ready.connect(self._on_icon_ready)

        self.view.download_clicked.connect(self.download_requested)
        self.view.open_clicked.connect(self.open_page_requested)

        self._rebuild_categories()
        self._apply_filter()
        QTimer.singleShot(0, self._update_grid_size)

    # ---------- data ----------
    @property
    def catalog(self) -> Catalog:
        return self.catalogs[self.source_key]

    def _on_source_changed(self, index: int) -> None:
        self.source_key = "360" if index == 0 else "huorong"
        self.category_key = "all"
        self.search.blockSignals(True)
        self.search.clear()
        self.search.blockSignals(False)
        self._rebuild_categories()
        self._apply_filter()
        self.view.scrollToTop()

    def _rebuild_categories(self) -> None:
        while self.category_layout.count():
            entry = self.category_layout.takeAt(0)
            if entry.widget():
                entry.widget().deleteLater()
        self._category_buttons.clear()
        self.category_group = QButtonGroup(self)
        self.category_group.setExclusive(True)
        for index, category in enumerate(self.catalog.categories):
            button = QPushButton(f"{category.name}   {len(category.items)}")
            button.setObjectName("CategoryButton")
            button.setCheckable(True)
            button.setChecked(category.key == self.category_key)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda _=False, key=category.key: self._on_category(key)
            )
            self.category_group.addButton(button, index)
            self.category_layout.addWidget(button)
            self._category_buttons.append(button)
        self.category_layout.addStretch(1)

    def _on_category(self, key: str) -> None:
        self.category_key = key
        self._apply_filter()
        self.view.scrollToTop()

    def _items(self) -> list[Item]:
        category = None
        for entry in self.catalog.categories:
            if entry.key == self.category_key:
                category = entry
                break
        return category.items if category else self.catalog.items

    def _apply_filter(self) -> None:
        items = self._items()
        query = self.search.text().strip().lower()
        if query:
            items = [item for item in items if query in item.name.lower()]
        self.model.set_items(items)
        total = len(self._items())
        if query:
            self.count_label.setText(f"找到 {len(items):,} 款软件 · 共 {total:,} 款")
        else:
            self.count_label.setText(f"共 {total:,} 款软件")
        self.stack.setCurrentWidget(self.view if items else self.empty)
        self.view.scrollToTop()

    # ---------- layout ----------
    def _update_grid_size(self) -> None:
        width = self.view.viewport().width()
        if width <= 0:
            return
        columns = max(2, min(4, (width - 10) // 236))
        cell_width = max(216, (width - 10) // columns)
        self.delegate.card_width = cell_width
        self.view.setGridSize(QSize(cell_width, CELL_HEIGHT))
        self.view.doItemsLayout()

    def _on_icon_ready(self, url: str) -> None:
        if url:
            self._icon_timer.start()

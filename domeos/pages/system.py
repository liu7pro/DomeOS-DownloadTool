from __future__ import annotations

from dataclasses import replace

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..data import Category, Catalog, Item, system_catalogs
from ..widgets import (
    Chip,
    ElidedLabel,
    EmptyState,
    IconBox,
    PageHeader,
    SearchBox,
    SegmentedControl,
    make_button,
)

PLATFORMS = [
    ("windows", "Windows 系统"),
    ("linux", "Linux 发行版"),
    ("pe", "PE 工具箱"),
]

ACCENTS = {
    "windows": ("#2563EB", "#EFF6FF"),
    "linux": ("#0E7490", "#ECFEFF"),
    "pe": ("#B45309", "#FFFBEB"),
}


class SystemCard(QFrame):
    download_requested = Signal(object)
    open_requested = Signal(object)

    def __init__(self, item: Item, accent: tuple[str, str], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.item = item
        self.setObjectName("SystemCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(100)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(13)
        icon_name = {"windows": "windows", "linux": "terminal", "pe": "wrench"}.get(
            item.category, "package"
        )
        layout.addWidget(IconBox(icon_name, 46, accent[0], accent[1]))

        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(4)
        name = ElidedLabel(item.name)
        name.setStyleSheet("font-size: 13px; font-weight: 600; color: #0F172A;")
        meta = QLabel(f"{item.size}   ·   {item.page}" if item.page else item.size)
        meta.setObjectName("Muted")
        text_box.addWidget(name)
        text_box.addWidget(meta)
        layout.addLayout(text_box, 1)

        if item.direct:
            button = make_button("高速下载", "primary", "download")
            button.setFixedHeight(34)
            button.clicked.connect(lambda: self.download_requested.emit(self.item))
        else:
            button = make_button("打开官网", "primary", "external")
            button.setFixedHeight(34)
            button.clicked.connect(lambda: self.open_requested.emit(self.item))
        layout.addWidget(button)


class SystemPage(QWidget):
    download_requested = Signal(object)
    open_page_requested = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageRoot")
        self.catalogs = system_catalogs()
        self.platform = "windows"
        self.category_key = "all"
        self._chips: list[Chip] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        root.addWidget(PageHeader("系统下载", "原版镜像 · 官方渠道 · 支持多连接高速下载"))

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)
        self.segment = SegmentedControl([label for _, label in PLATFORMS])
        self.segment.current_changed.connect(self._on_platform_changed)
        toolbar.addWidget(self.segment)
        toolbar.addStretch(1)
        self.search = SearchBox("搜索 Windows 镜像")
        self.search.setFixedWidth(280)
        toolbar.addWidget(self.search)
        root.addLayout(toolbar)

        self.chip_host = QWidget()
        self.chip_layout = QHBoxLayout(self.chip_host)
        self.chip_layout.setContentsMargins(0, 0, 0, 0)
        self.chip_layout.setSpacing(8)
        root.addWidget(self.chip_host)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.grid_host = QWidget()
        self.grid_host.setObjectName("PageRoot")
        self.grid = QGridLayout(self.grid_host)
        self.grid.setContentsMargins(0, 2, 10, 8)
        self.grid.setHorizontalSpacing(12)
        self.grid.setVerticalSpacing(12)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.grid_host)
        root.addWidget(self.scroll, 1)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(160)
        self._search_timer.timeout.connect(self._rebuild_cards)
        self.search.textChanged.connect(lambda _: self._search_timer.start())

        self._rebuild_chips()
        self._rebuild_cards()

    # ---------- data ----------
    @property
    def catalog(self) -> Catalog:
        return self.catalogs[self.platform]

    def _on_platform_changed(self, index: int) -> None:
        self.platform = PLATFORMS[index][0]
        self.category_key = "all"
        placeholders = {
            "windows": "搜索 Windows 镜像",
            "linux": "搜索 Linux 发行版",
            "pe": "搜索 PE 工具",
        }
        self.search.setPlaceholderText(placeholders[self.platform])
        self.search.clear()
        self._rebuild_chips()
        self._rebuild_cards()

    def _rebuild_chips(self) -> None:
        while self.chip_layout.count():
            entry = self.chip_layout.takeAt(0)
            if entry.widget():
                entry.widget().deleteLater()
        self._chips.clear()
        self.chip_group = QButtonGroup(self)
        self.chip_group.setExclusive(True)
        for index, category in enumerate(self.catalog.categories):
            label = f"{category.name}  {len(category.items)}"
            chip = Chip(label)
            chip.setChecked(category.key == self.category_key)
            chip.clicked.connect(lambda _=False, key=category.key: self._on_category(key))
            self.chip_group.addButton(chip, index)
            self.chip_layout.addWidget(chip)
            self._chips.append(chip)
        self.chip_layout.addStretch(1)

    def _on_category(self, key: str) -> None:
        self.category_key = key
        self._rebuild_cards()

    def _filtered_items(self) -> list[Item]:
        category: Category | None = None
        for entry in self.catalog.categories:
            if entry.key == self.category_key:
                category = entry
                break
        items = category.items if category else self.catalog.items
        query = self.search.text().strip().lower()
        if query:
            items = [
                item
                for item in items
                if query in item.name.lower() or query in item.page.lower()
            ]
        return items

    def _rebuild_cards(self) -> None:
        while self.grid.count():
            entry = self.grid.takeAt(0)
            widget = entry.widget()
            if widget is not None:
                widget.deleteLater()
        items = self._filtered_items()
        if not items:
            empty = EmptyState(
                "没有找到匹配的资源", "换个关键词，或切换分类后再试", "search"
            )
            self.grid.addWidget(empty, 0, 0, 1, 2)
            return
        accent = ACCENTS[self.platform]
        for index, item in enumerate(items):
            item = replace(item, category=self.platform)
            card = SystemCard(item, accent)
            card.download_requested.connect(self.download_requested)
            card.open_requested.connect(self.open_page_requested)
            self.grid.addWidget(card, index // 2, index % 2)

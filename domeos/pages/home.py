from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPainterPath
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..config import APP_VERSION
from ..data import Item, library_totals, software_360
from ..downloader import DownloadManager
from ..iconloader import IconLoader
from ..theme import C
from ..widgets import (
    AvatarBox,
    ElidedLabel,
    PageHeader,
    QuickCard,
    SectionHeader,
    StatCard,
    make_button,
    make_icon_button,
)


class HeroCard(QFrame):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("HeroCard")
        self.setFixedHeight(196)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(5)

        tag = QLabel(f"DOMEOS DOWNLOADTOOL  ·  V{APP_VERSION}")
        tag.setObjectName("HeroTag")
        layout.addWidget(tag)

        title = QLabel("让下载，简单一点")
        title.setObjectName("HeroTitle")
        layout.addWidget(title)

        subtitle = QLabel("2,000+ 软件资源  ·  系统镜像  ·  多连接高速下载  ·  断点续传")
        subtitle.setObjectName("HeroSub")
        layout.addWidget(subtitle)

        layout.addSpacing(14)
        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.browse_button = make_button("浏览软件宝库", "hero_primary")
        self.browse_button.setObjectName("HeroPrimary")
        self.system_button = make_button("下载系统镜像", "hero_ghost")
        self.system_button.setObjectName("HeroGhost")
        buttons.addWidget(self.browse_button)
        buttons.addWidget(self.system_button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        layout.addStretch(1)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        rect = QRectF(self.rect())
        path = QPainterPath()
        path.addRoundedRect(rect, 18, 18)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        gradient.setColorAt(0, QColor(C["hero_from"]))
        gradient.setColorAt(1, QColor(C["hero_to"]))
        painter.fillPath(path, gradient)

        painter.save()
        painter.setClipPath(path)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, 18))
        painter.drawEllipse(QRectF(self.width() - 210, -90, 300, 300))
        painter.setBrush(QColor(255, 255, 255, 12))
        painter.drawEllipse(QRectF(self.width() - 310, 40, 240, 240))
        painter.setOpacity(0.16)
        pixmap = icons.pixmap("download-cloud", 128, "#FFFFFF", 1.4)
        painter.drawPixmap(
            QRectF(self.width() - 208, 36, 128, 128), pixmap, QRectF(pixmap.rect())
        )
        painter.restore()
        painter.end()


class AppTile(QFrame):
    open_requested = Signal(object)
    download_requested = Signal(object)

    def __init__(
        self,
        item: Item,
        loader: IconLoader,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.item = item
        self.loader = loader
        self.setObjectName("AppTile")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedHeight(64)
        self.setToolTip(f"{item.name}\n点击卡片查看官方页面")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 10, 10)
        layout.setSpacing(10)
        self.avatar = AvatarBox(42, 11)
        self.avatar.set_letter(item.name)
        layout.addWidget(self.avatar)

        text_box = QVBoxLayout()
        text_box.setContentsMargins(0, 0, 0, 0)
        text_box.setSpacing(2)
        name = ElidedLabel(item.name)
        name.setStyleSheet("font-size: 12px; font-weight: 600; color: #0F172A;")
        meta = QLabel(item.size or item.source)
        meta.setObjectName("Muted")
        text_box.addWidget(name)
        text_box.addWidget(meta)
        layout.addLayout(text_box, 1)

        button = make_icon_button("download", "内置高速下载", C["accent"])
        button.setFixedSize(30, 30)
        button.clicked.connect(lambda: self.download_requested.emit(self.item))
        layout.addWidget(button)

        pixmap = loader.pixmap(item.icon) if item.icon else None
        if pixmap is not None:
            self.avatar.set_pixmap(pixmap)
        elif item.icon:
            loader.icon_ready.connect(self._on_icon_ready)
        else:
            self.avatar.set_icon("file", "#64748B", "#F1F5F9")

    def _on_icon_ready(self, url: str) -> None:
        if url == self.item.icon:
            pixmap = self.loader.pixmap(url)
            if pixmap is not None:
                self.avatar.set_pixmap(pixmap)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.open_requested.emit(self.item)
        super().mouseReleaseEvent(event)


class HomePage(QWidget):
    navigate = Signal(str)
    download_requested = Signal(object)
    open_page_requested = Signal(object)

    def __init__(
        self,
        downloads: DownloadManager,
        loader: IconLoader,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PageRoot")
        self.downloads = downloads
        self.loader = loader

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        root.addWidget(scroll)

        content = QWidget()
        content.setObjectName("PageRoot")
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 10, 4)
        layout.setSpacing(18)

        header = PageHeader("首页", "欢迎使用 DomeOS 下载器 · 一站式软件与系统获取")
        layout.addWidget(header)

        hero = HeroCard()
        hero.browse_button.clicked.connect(lambda: self.navigate.emit("software"))
        hero.system_button.clicked.connect(lambda: self.navigate.emit("system"))
        layout.addWidget(hero)

        software_count, system_count, category_count = library_totals()
        stats = QHBoxLayout()
        stats.setSpacing(12)
        stats.addWidget(
            StatCard("grid", f"{software_count:,}", "软件资源", "#2563EB", "#EFF6FF")
        )
        stats.addWidget(
            StatCard("monitor", f"{system_count}", "镜像与工具", "#0E7490", "#ECFEFF")
        )
        stats.addWidget(
            StatCard("gauge", "8", "分段下载线程", "#7C3AED", "#F5F3FF")
        )
        stats.addWidget(
            StatCard("layers", f"{category_count}", "软件分类", "#B45309", "#FFFBEB")
        )
        layout.addLayout(stats)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(12)
        system_card = QuickCard(
            "monitor", "系统下载", "Windows / Linux / PE 工具", "#0E7490", "#ECFEFF"
        )
        system_card.clicked.connect(lambda: self.navigate.emit("system"))
        software_card = QuickCard(
            "grid", "软件宝库", "2,000+ 款软件，官方下载地址"
        )
        software_card.clicked.connect(lambda: self.navigate.emit("software"))
        download_card = QuickCard(
            "download", "下载管理", "多连接分段下载 · 断点续传", "#7C3AED", "#F5F3FF"
        )
        download_card.clicked.connect(lambda: self.navigate.emit("downloads"))
        quick_row.addWidget(system_card)
        quick_row.addWidget(software_card)
        quick_row.addWidget(download_card)
        layout.addLayout(quick_row)

        popular_row = QHBoxLayout()
        popular_row.setContentsMargins(0, 2, 0, 0)
        section = SectionHeader("热门软件", "来自 360 软件宝库 · 点击卡片查看官网")
        popular_row.addWidget(section, 1)
        more = make_button("查看全部", "link")
        more.setCursor(Qt.CursorShape.PointingHandCursor)
        more.clicked.connect(lambda: self.navigate.emit("software"))
        popular_row.addWidget(more)
        layout.addLayout(popular_row)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        for index, item in enumerate(self._popular_items()):
            tile = AppTile(item, self.loader)
            tile.open_requested.connect(self.open_page_requested)
            tile.download_requested.connect(self.download_requested)
            grid.addWidget(tile, index // 4, index % 4)
        for column in range(4):
            grid.setColumnStretch(column, 1)
        layout.addLayout(grid)
        layout.addStretch(1)

    @staticmethod
    def _popular_items() -> list[Item]:
        catalog = software_360()
        preferred = ("ltgj", "sprj", "yyrj", "llq", "bgrj", "yskl", "xzgj", "aqsd")
        by_key = {category.key: category for category in catalog.categories}
        result: list[Item] = []
        for key in preferred:
            category = by_key.get(key)
            if category and category.items:
                result.append(category.items[0])
        return result

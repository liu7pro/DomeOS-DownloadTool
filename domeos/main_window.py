from __future__ import annotations

from PySide6.QtCore import QSettings, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from . import icons
from .config import APP_NAME, APP_VERSION, asset_path
from .data import Item
from .downloader import DownloadManager
from .iconloader import IconLoader
from .pages.about import AboutPage
from .pages.downloads import DownloadsPage
from .pages.home import HomePage
from .pages.software import SoftwarePage
from .pages.system import SystemPage
from .widgets import Toast


class NavButton(QPushButton):
    def __init__(self, text: str, icon_name: str, parent: QWidget | None = None) -> None:
        super().__init__(icons.nav_icon(icon_name, 19), f"  {text}", parent)
        self.setObjectName("NavButton")
        self.setCheckable(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(19, 19))
        self.setFixedHeight(42)
        self._badge = QLabel(self)
        self._badge.setObjectName("NavBadge")
        self._badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._badge.hide()

    def set_badge(self, count: int) -> None:
        if count <= 0:
            self._badge.hide()
            return
        self._badge.setText(str(count) if count < 100 else "99+")
        self._badge.adjustSize()
        self._badge.setFixedHeight(18)
        self._badge.show()
        self._position_badge()

    def _position_badge(self) -> None:
        width = max(18, self._badge.sizeHint().width() + 8)
        height = 18
        self._badge.setFixedSize(width, height)
        self._badge.move(self.width() - width - 12, (self.height() - height) // 2)
        self._badge.raise_()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self._badge.isVisible():
            self._position_badge()


class Sidebar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedWidth(226)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 18, 14, 16)
        layout.setSpacing(6)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(6, 0, 6, 0)
        brand_row.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(icons.brand_pixmap(40))
        logo.setFixedSize(40, 40)
        brand_row.addWidget(logo)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(0)
        brand_name = QLabel("DomeOS 下载器")
        brand_name.setObjectName("BrandName")
        brand_sub = QLabel("DOWNLOADTOOL")
        brand_sub.setObjectName("BrandSub")
        brand_text.addWidget(brand_name)
        brand_text.addWidget(brand_sub)
        brand_row.addLayout(brand_text)
        brand_row.addStretch(1)
        layout.addLayout(brand_row)
        layout.addSpacing(18)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: list[NavButton] = []

        self._add_section(layout, "浏览")
        self._add_nav(layout, "首页", "home")
        self._add_nav(layout, "系统下载", "monitor")
        self._add_nav(layout, "软件宝库", "grid")
        layout.addSpacing(10)
        self._add_section(layout, "任务")
        self._add_nav(layout, "下载管理", "download")
        layout.addSpacing(10)
        self._add_section(layout, "其他")
        self._add_nav(layout, "关于软件", "info")
        layout.addStretch(1)

        footer = QFrame()
        footer.setObjectName("SidebarFooter")
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(12, 10, 12, 10)
        footer_layout.setSpacing(2)
        footer_title = QLabel("DomeOS DownloadTool")
        footer_title.setObjectName("SidebarFooterTitle")
        footer_sub = QLabel(f"v{APP_VERSION}  ·  轻量重构版")
        footer_sub.setObjectName("SidebarFooterSub")
        footer_layout.addWidget(footer_title)
        footer_layout.addWidget(footer_sub)
        layout.addWidget(footer)

    def _add_section(self, layout: QVBoxLayout, text: str) -> None:
        label = QLabel(text)
        label.setObjectName("SidebarSection")
        label.setFixedHeight(26)
        layout.addWidget(label)

    def _add_nav(self, layout: QVBoxLayout, text: str, icon_name: str) -> None:
        button = NavButton(text, icon_name)
        self.group.addButton(button, len(self.buttons))
        layout.addWidget(button)
        self.buttons.append(button)


class MainWindow(QMainWindow):
    PAGE_KEYS = ["home", "system", "software", "downloads", "about"]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(QIcon(str(asset_path("app_icon.ico"))))
        self.resize(1280, 800)
        self.setMinimumSize(1100, 680)

        self.settings = QSettings()
        geometry = self.settings.value("window_geometry")
        if geometry is not None:
            self.restoreGeometry(geometry)

        self.icons_loader = IconLoader(self)
        self.downloads = DownloadManager(self)

        central = QWidget()
        central.setObjectName("ContentArea")
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.sidebar = Sidebar()
        layout.addWidget(self.sidebar)

        content = QWidget()
        content.setObjectName("ContentArea")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(26, 22, 24, 20)
        content_layout.setSpacing(0)
        self.stack = QStackedWidget()
        content_layout.addWidget(self.stack)
        layout.addWidget(content, 1)

        self.home = HomePage(self.downloads, self.icons_loader)
        self.system = SystemPage()
        self.software = SoftwarePage(self.icons_loader)
        self.downloads_page = DownloadsPage(self.downloads, self.icons_loader)
        self.about = AboutPage()
        for page in (self.home, self.system, self.software, self.downloads_page, self.about):
            self.stack.addWidget(page)

        self.toast = Toast(central)

        self.sidebar.group.idClicked.connect(self._on_nav_clicked)
        self.home.navigate.connect(self.switch_page)
        self.home.download_requested.connect(self._download_item)
        self.home.open_page_requested.connect(self._open_item)
        self.system.download_requested.connect(self._download_item)
        self.system.open_page_requested.connect(self._open_item)
        self.software.download_requested.connect(self._download_item)
        self.software.open_page_requested.connect(self._open_item)
        self.downloads_page.toast_requested.connect(self.toast.show_message)
        self.downloads.task_added.connect(self._on_task_added)
        self.downloads.task_state_changed.connect(lambda _: self._update_badge())
        self.downloads.tasks_changed.connect(self._update_badge)
        self.downloads.active_count_changed.connect(lambda _: self._update_badge())

        for index, key in enumerate(self.PAGE_KEYS):
            shortcut = QShortcut(QKeySequence(f"Ctrl+{index + 1}"), self)
            shortcut.activated.connect(lambda key=key: self.switch_page(key))

        self.switch_page("home")
        self._update_badge()
        self._badge_timer = QTimer(self)
        self._badge_timer.setInterval(1000)
        self._badge_timer.timeout.connect(self._update_badge)
        self._badge_timer.start()

        if self.downloads.unfinished_count() > 0:
            QTimer.singleShot(
                900,
                lambda: self.toast.show_message(
                    f"发现 {self.downloads.unfinished_count()} 个未完成任务，可在下载管理中继续"
                ),
            )

    # ---------- navigation ----------
    def _on_nav_clicked(self, index: int) -> None:
        self.switch_page(self.PAGE_KEYS[index])

    def switch_page(self, key: str) -> None:
        if key not in self.PAGE_KEYS:
            return
        index = self.PAGE_KEYS.index(key)
        self.stack.setCurrentIndex(index)
        self.sidebar.buttons[index].setChecked(True)
        if key == "downloads":
            self.downloads_page._tick()  # noqa: SLF001

    # ---------- actions ----------
    def _download_item(self, item: Item) -> None:
        task = self.downloads.add(
            url=item.url,
            name=item.name,
            filename=item.filename,
            icon_url=item.icon,
            source=item.source,
            page=item.page,
        )
        if task is not None:
            self.toast.show_message(f"已加入下载队列：{item.name}")

    def _open_item(self, item: Item) -> None:
        target = item.official or item.url
        if target:
            QDesktopServices.openUrl(QUrl(target))

    def _on_task_added(self, task) -> None:
        self._update_badge()

    def _update_badge(self) -> None:
        self.sidebar.buttons[3].set_badge(self.downloads.unfinished_count())

    # ---------- window ----------
    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        screen = QGuiApplication.screenAt(self.frameGeometry().center())
        if screen and not self.settings.contains("window_geometry"):
            center = screen.availableGeometry().center()
            self.move(center - self.rect().center())

    def closeEvent(self, event) -> None:  # noqa: N802
        self.settings.setValue("window_geometry", self.saveGeometry())
        self.downloads.shutdown()
        super().closeEvent(event)

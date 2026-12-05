from __future__ import annotations

import time
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..downloader import DownloadManager, DownloadTask
from ..iconloader import IconLoader
from ..widgets import (
    AvatarBox,
    ElidedLabel,
    EmptyState,
    PageHeader,
    StatCard,
    make_button,
    make_icon_button,
)

STATUS_TEXT = {
    "queued": "排队等待中",
    "probing": "正在连接服务器",
    "downloading": "下载中",
    "pausing": "正在暂停",
    "paused": "已暂停",
    "completed": "已完成",
    "failed": "下载失败",
    "canceled": "已取消",
}


def format_bytes(value: int | float) -> str:
    value = float(max(0, value))
    if value < 1024:
        return f"{int(value)} B"
    value /= 1024
    if value < 1024:
        return f"{value:.1f} KB"
    value /= 1024
    if value < 1024:
        return f"{value:.1f} MB"
    value /= 1024
    return f"{value:.2f} GB"


def format_speed(value: float) -> str:
    return f"{format_bytes(value)}/s"


def format_eta(seconds: float) -> str:
    seconds = int(max(0, seconds))
    if seconds >= 3600:
        return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"
    return f"{seconds // 60:02d}:{seconds % 60:02d}"


class TaskRow(QFrame):
    notify = Signal(str)

    def __init__(
        self,
        task: DownloadTask,
        manager: DownloadManager,
        loader: IconLoader,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.task = task
        self.manager = manager
        self.loader = loader
        self._last_bytes: int | None = None
        self._last_time = time.monotonic()
        self._speed = 0.0
        self._last_status = ""
        self.setObjectName("TaskCard")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(104)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 13, 14, 13)
        layout.setSpacing(13)

        self.avatar = AvatarBox(46, 12)
        ext = Path(task.filename).suffix.lstrip(".").upper()
        self.avatar.set_pixmap(icons.file_badge_pixmap(ext or "FILE", 46))
        layout.addWidget(self.avatar)

        center = QVBoxLayout()
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(5)
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        self.name_label = ElidedLabel(task.name)
        self.name_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #0F172A;")
        top_row.addWidget(self.name_label, 1)
        self.percent_label = QLabel("")
        self.percent_label.setStyleSheet("font-size: 12px; font-weight: 700; color: #2563EB;")
        top_row.addWidget(self.percent_label)
        center.addLayout(top_row)

        self.meta_label = ElidedLabel("")
        self.meta_label.setObjectName("TaskMeta")
        center.addWidget(self.meta_label)

        self.progress = QProgressBar()
        self.progress.setObjectName("TaskProgress")
        self.progress.setRange(0, 1000)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        center.addWidget(self.progress)
        layout.addLayout(center, 1)

        actions = QHBoxLayout()
        actions.setSpacing(6)
        actions.setContentsMargins(8, 0, 0, 0)

        self.primary_button = make_icon_button("pause", "暂停")
        self.open_button = make_button("打开文件", "soft", "file")
        self.open_button.setFixedHeight(32)
        self.open_button.hide()
        self.folder_button = make_icon_button("folder", "打开所在文件夹")
        self.remove_button = make_icon_button("trash", "移除任务", "#94A3B8")

        actions.addWidget(self.primary_button)
        actions.addWidget(self.open_button)
        actions.addWidget(self.folder_button)
        actions.addWidget(self.remove_button)
        layout.addLayout(actions)

        self.primary_button.clicked.connect(self._primary_action)
        self.open_button.clicked.connect(lambda: self.manager.open_file(self.task))
        self.folder_button.clicked.connect(lambda: self.manager.open_folder(self.task.dest))
        self.remove_button.clicked.connect(self._remove)

        self.loader.icon_ready.connect(self._on_icon_ready)
        self.refresh()

    def _on_icon_ready(self, url: str) -> None:
        if url == self.task.icon_url:
            pixmap = self.loader.pixmap(url)
            if pixmap is not None:
                self.avatar.set_pixmap(pixmap)

    def _load_icon(self) -> None:
        if self.task.icon_url:
            pixmap = self.loader.pixmap(self.task.icon_url)
            if pixmap is not None:
                self.avatar.set_pixmap(pixmap)

    def _primary_action(self) -> None:
        status = self.task.status
        if status == "completed":
            self.manager.open_file(self.task)
        elif status == "failed":
            self.manager.retry(self.task)
            self.notify.emit("已重新开始任务")
        elif status == "paused":
            self.manager.resume(self.task)
        elif status in ("downloading", "probing"):
            self.manager.pause(self.task)
        self.refresh()

    def _remove(self) -> None:
        self.manager.remove(self.task)
        self.notify.emit("任务已移除")

    def refresh(self) -> float:
        downloaded, size, status, error = self.task.read_progress()
        now = time.monotonic()
        if status in ("downloading", "probing"):
            if self._last_bytes is not None:
                elapsed = max(0.001, now - self._last_time)
                instant = max(0.0, (downloaded - self._last_bytes) / elapsed)
                self._speed = instant if self._speed <= 0 else self._speed * 0.55 + instant * 0.45
            self._last_bytes = downloaded
            self._last_time = now
        else:
            self._speed = 0.0
            self._last_bytes = downloaded
            self._last_time = now

        if self.task.icon_url and not self.avatar.has_pixmap():
            self._load_icon()

        fraction = downloaded / size if size > 0 else 0.0
        percent = f"{fraction * 100:.0f}%" if size > 0 else ""
        if status == "completed":
            percent = "100%"
        elif status in ("failed", "canceled"):
            percent = "--"
        self.percent_label.setText(percent)

        if status == "downloading":
            if size > 0:
                meta = (
                    f"下载中 · {format_speed(self._speed)} · "
                    f"{format_bytes(downloaded)} / {format_bytes(size)}"
                )
                if self._speed > 0:
                    meta += f" · 剩余 {format_eta((size - downloaded) / self._speed)}"
            else:
                meta = f"下载中 · {format_speed(self._speed)} · {format_bytes(downloaded)}"
        elif status == "probing":
            meta = "正在连接服务器，获取文件信息…"
        elif status == "pausing":
            meta = "正在暂停，稍候…"
        elif status == "paused":
            total = format_bytes(size) if size > 0 else "未知大小"
            meta = f"已暂停 · 已下载 {format_bytes(downloaded)} / {total}"
        elif status == "completed":
            meta = f"已完成 · {format_bytes(size or downloaded)} · 已保存到 {self.task.dest.parent}"
        elif status == "failed":
            meta = error or "下载失败，请重试"
        elif status == "queued":
            meta = "排队等待中，即将开始下载…"
        else:
            meta = STATUS_TEXT.get(status, status)

        self.meta_label.set_full_text(meta)
        if status == "failed":
            self.meta_label.setStyleSheet("color: #DC2626; font-size: 10.5px;")
        else:
            self.meta_label.setStyleSheet("color: #8B99AE; font-size: 11px;")

        if status == "downloading" and size <= 0:
            self.progress.setRange(0, 0)
            self.progress.show()
        elif status in ("failed", "canceled"):
            self.progress.setRange(0, 1000)
            self.progress.setValue(0)
            self.progress.hide()
        else:
            self.progress.setRange(0, 1000)
            self.progress.setValue(1000 if status == "completed" else int(fraction * 1000))
            self.progress.show()
            done = status == "completed"
            if done != bool(self.progress.property("done")):
                self.progress.setProperty("done", done)
                self.progress.style().unpolish(self.progress)
                self.progress.style().polish(self.progress)

        if status != self._last_status:
            self._last_status = status
            self._apply_actions(status)
        return self._speed

    def _apply_actions(self, status: str) -> None:
        self.primary_button.show()
        self.open_button.hide()
        self.folder_button.show()
        self.remove_button.show()
        if status == "completed":
            self.primary_button.hide()
            self.open_button.show()
            self.primary_button.setIcon(icons.icon("play", 16, "#2563EB"))
            self.primary_button.setToolTip("继续")
        elif status == "failed":
            self.primary_button.setIcon(icons.icon("refresh", 16, "#2563EB"))
            self.primary_button.setToolTip("重试")
            self.primary_button.setEnabled(True)
        elif status == "paused":
            self.primary_button.setIcon(icons.icon("play", 16, "#2563EB"))
            self.primary_button.setToolTip("继续")
            self.primary_button.setEnabled(True)
        elif status in ("downloading", "probing"):
            self.primary_button.setIcon(icons.icon("pause", 16, "#475569"))
            self.primary_button.setToolTip("暂停")
            self.primary_button.setEnabled(True)
        elif status == "pausing":
            self.primary_button.setIcon(icons.icon("pause", 16, "#94A3B8"))
            self.primary_button.setToolTip("正在暂停")
            self.primary_button.setEnabled(False)
        else:
            self.primary_button.setIcon(icons.icon("clock", 16, "#94A3B8"))
            self.primary_button.setToolTip("等待中")
            self.primary_button.setEnabled(False)


class DownloadsPage(QWidget):
    toast_requested = Signal(str)

    def __init__(
        self,
        manager: DownloadManager,
        loader: IconLoader,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("PageRoot")
        self.manager = manager
        self.loader = loader
        self.rows: dict[str, TaskRow] = {}

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        self.header = PageHeader("下载管理", "多连接分段下载 · 支持断点续传")
        open_button = make_button("打开下载目录", "ghost", "folder")
        open_button.clicked.connect(lambda: self.manager.open_folder())
        self.clear_button = make_button("清除已完成", "ghost")
        self.clear_button.clicked.connect(self._clear_completed)
        self.header.add_action(self.clear_button)
        self.header.add_action(open_button)
        root.addWidget(self.header)

        summary = QHBoxLayout()
        summary.setSpacing(12)
        self.active_card = StatCard("download", "0", "进行中的任务", "#2563EB", "#EFF6FF")
        self.done_card = StatCard("check", "0", "已完成任务", "#059669", "#ECFDF5")
        self.speed_card = StatCard("gauge", "0 B/s", "当前下载速度", "#7C3AED", "#F5F3FF")
        summary.addWidget(self.active_card)
        summary.addWidget(self.done_card)
        summary.addWidget(self.speed_card)
        root.addLayout(summary)

        path_row = QHBoxLayout()
        path_row.setSpacing(8)
        folder_icon = QLabel()
        folder_icon.setPixmap(icons.pixmap("folder", 15, "#94A3B8"))
        path_row.addWidget(folder_icon)
        self.path_label = ElidedLabel(str(self.manager.download_dir))
        self.path_label.setObjectName("Muted")
        path_row.addWidget(self.path_label, 1)
        change_button = make_button("更改目录", "link")
        change_button.clicked.connect(self._change_dir)
        path_row.addWidget(change_button)
        root.addLayout(path_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list_host = QWidget()
        self.list_host.setObjectName("PageRoot")
        self.list_layout = QVBoxLayout(self.list_host)
        self.list_layout.setContentsMargins(0, 0, 10, 4)
        self.list_layout.setSpacing(10)
        self.list_layout.addStretch(1)
        scroll.setWidget(self.list_host)

        self.empty = EmptyState(
            "暂无下载任务",
            "在「软件宝库」或「系统下载」中点击下载，任务会出现在这里",
            "inbox",
        )
        self.stack = QStackedWidget()
        self.stack.addWidget(scroll)
        self.stack.addWidget(self.empty)
        root.addWidget(self.stack, 1)

        self.manager.tasks_changed.connect(self._rebuild)
        self.manager.task_finished.connect(self._on_finished)
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self._rebuild()

    # ---------- build ----------
    def _rebuild(self) -> None:
        for row in self.rows.values():
            row.deleteLater()
        self.rows.clear()
        while self.list_layout.count():
            entry = self.list_layout.takeAt(0)
            widget = entry.widget()
            if widget is not None:
                widget.deleteLater()
        for task in self.manager.tasks:
            row = TaskRow(task, self.manager, self.loader)
            row.notify.connect(self.toast_requested)
            self.rows[task.id] = row
            self.list_layout.addWidget(row)
        self.list_layout.addStretch(1)
        self.stack.setCurrentIndex(0 if self.rows else 1)
        self._tick()

    def _tick(self) -> None:
        total_speed = 0.0
        for row in list(self.rows.values()):
            total_speed += row.refresh()
        active = sum(1 for task in self.manager.tasks if task.is_active)
        done = sum(1 for task in self.manager.tasks if task.status == "completed")
        self.active_card.value_label.setText(str(active))
        self.done_card.value_label.setText(str(done))
        self.speed_card.value_label.setText(format_speed(total_speed))
        self.clear_button.setEnabled(self.manager.has_completed())
        current = str(self.manager.download_dir)
        if self.path_label.full_text() != current:
            self.path_label.set_full_text(current)

    # ---------- actions ----------
    def _change_dir(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, "选择下载目录", str(self.manager.download_dir)
        )
        if path:
            self.manager.set_download_dir(path)
            self.path_label.set_full_text(path)
            self.toast_requested.emit(f"下载目录已切换到 {path}")

    def _clear_completed(self) -> None:
        self.manager.clear_completed()
        self.toast_requested.emit("已清除完成记录")

    def _on_finished(self, task: DownloadTask, ok: bool) -> None:
        if ok:
            self.toast_requested.emit(f"下载完成：{task.filename}")
        else:
            self.toast_requested.emit(f"下载失败：{task.name}")

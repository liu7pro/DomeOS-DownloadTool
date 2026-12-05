from __future__ import annotations

import hashlib
import time
from collections import OrderedDict

from PySide6.QtCore import QObject, QUrl, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtNetwork import QNetworkAccessManager, QNetworkReply, QNetworkRequest

from .config import USER_AGENT, cache_dir


class IconLoader(QObject):
    """异步加载网络图标，带内存 / 磁盘缓存与并发上限。

    列表滚动时只请求当前可见行的图标，避免上千个请求同时打满 UI 线程。
    """

    icon_ready = Signal(str)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._nam = QNetworkAccessManager(self)
        self._memory: OrderedDict[str, QPixmap] = OrderedDict()
        self._queue: list[str] = []
        self._queued: set[str] = set()
        self._inflight: dict[object, str] = {}
        self._failed: dict[str, float] = {}
        self._disk_checked: set[str] = set()
        self._memory_limit = 400
        self._queue_limit = 360
        self._max_inflight = 6
        self._cache_dir = cache_dir()

    # ---------- public ----------
    def pixmap(self, url: str) -> QPixmap | None:
        if not url:
            return None
        cached = self._memory.get(url)
        if cached is not None:
            self._memory.move_to_end(url)
            return cached
        if url not in self._disk_checked:
            self._disk_checked.add(url)
            path = self._disk_path(url)
            if path.exists():
                pixmap = QPixmap(str(path))
                if not pixmap.isNull():
                    self._remember(url, pixmap)
                    return pixmap
        self.request(url)
        return None

    def request(self, url: str) -> None:
        if not url:
            return
        if url in self._memory or url in self._queued or any(v == url for v in self._inflight.values()):
            return
        failed_at = self._failed.get(url)
        if failed_at and time.monotonic() - failed_at < 600:
            return
        self._queue.append(url)
        self._queued.add(url)
        if len(self._queue) > self._queue_limit:
            stale = self._queue.pop(0)
            self._queued.discard(stale)
        self._pump()

    # ---------- internals ----------
    def _disk_path(self, url: str):
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()
        return self._cache_dir / f"{digest}.png"

    def _remember(self, url: str, pixmap: QPixmap) -> None:
        self._memory[url] = pixmap
        self._memory.move_to_end(url)
        while len(self._memory) > self._memory_limit:
            self._memory.popitem(last=False)

    def _pump(self) -> None:
        while len(self._inflight) < self._max_inflight and self._queue:
            url = self._queue.pop()  # LIFO：优先加载当前视口最新请求
            self._queued.discard(url)
            request = QNetworkRequest(QUrl(url))
            request.setHeader(
                QNetworkRequest.KnownHeaders.UserAgentHeader, USER_AGENT
            )
            request.setAttribute(
                QNetworkRequest.Attribute.CacheLoadControlAttribute,
                QNetworkRequest.CacheLoadControl.PreferCache,
            )
            request.setTransferTimeout(10000)
            reply = self._nam.get(request)
            self._inflight[reply] = url
            reply.finished.connect(lambda r=reply: self._on_finished(r))

    def _on_finished(self, reply) -> None:
        url = self._inflight.pop(reply, "")
        try:
            if reply.error() == QNetworkReply.NetworkError.NoError:
                data = reply.readAll()
                pixmap = QPixmap()
                if pixmap.loadFromData(data) and not pixmap.isNull():
                    if pixmap.width() > 160 or pixmap.height() > 160:
                        pixmap = pixmap.scaled(
                            128,
                            128,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    self._remember(url, pixmap)
                    try:
                        pixmap.save(str(self._disk_path(url)), "PNG")
                    except OSError:
                        pass
                    self.icon_ready.emit(url)
                else:
                    self._failed[url] = time.monotonic()
            else:
                self._failed[url] = time.monotonic()
        finally:
            reply.deleteLater()
            self._pump()

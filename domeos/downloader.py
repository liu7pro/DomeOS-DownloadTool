from __future__ import annotations

import json
import logging
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlparse

import requests
from PySide6.QtCore import QObject, QSettings, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices

from .config import (
    MAX_ACTIVE_TASKS,
    SEGMENT_COUNT,
    USER_AGENT,
    default_download_dir,
    task_store_dir,
)

log = logging.getLogger(__name__)

CHUNK_SIZE = 256 * 1024
TIMEOUT = (10, 45)
MAX_RETRIES = 3


class DownloadError(Exception):
    pass


@dataclass
class Segment:
    start: int
    end: int
    done: int = 0

    @property
    def length(self) -> int:
        return max(0, self.end - self.start)

    @property
    def finished(self) -> bool:
        return self.done >= self.length

    def to_list(self) -> list[int]:
        return [self.start, self.end, self.done]

    @classmethod
    def from_list(cls, value: list[int]) -> Segment:
        return cls(int(value[0]), int(value[1]), int(value[2]))


def sanitize_filename(name: str) -> str:
    name = unquote(name or "").strip().replace("\x00", "")
    name = re.sub(r'[\\/:*?"<>|\r\n\t]+', "_", name)
    name = name.strip(" .")
    if not name:
        name = "download"
    if len(name) > 140:
        suffix = Path(name).suffix
        name = name[: 140 - len(suffix)] + suffix
    return name


def filename_from_url(url: str) -> str:
    path = urlparse(url).path
    name = Path(unquote(path)).name
    if not name or name in ("", "/"):
        return "download"
    return sanitize_filename(name)


def part_path_for(dest: Path) -> Path:
    return dest.with_name(dest.name + ".domepart")


def unique_path(directory: Path, filename: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    filename = sanitize_filename(filename)
    base = Path(filename)
    stem, suffix = base.stem, base.suffix
    candidate = directory / filename
    index = 1
    while candidate.exists() or part_path_for(candidate).exists():
        candidate = directory / f"{stem} ({index}){suffix}"
        index += 1
    return candidate


def _parse_content_disposition(value: str) -> str:
    if not value:
        return ""
    match = re.search(r"filename\*\s*=\s*UTF-8''([^;]+)", value, re.IGNORECASE)
    if match:
        return sanitize_filename(unquote(match.group(1).strip().strip('"')))
    match = re.search(r'filename\s*=\s*"?([^";]+)"?', value, re.IGNORECASE)
    if match:
        return sanitize_filename(match.group(1).strip())
    return ""


class DownloadTask(QObject):
    state_changed = Signal(object)
    finished = Signal(object, bool)

    def __init__(
        self,
        url: str,
        name: str = "",
        filename: str = "",
        icon_url: str = "",
        source: str = "",
        page: str = "",
        task_id: str | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.id = task_id or uuid.uuid4().hex
        self.url = url
        self.resolved_url = url
        self.name = name or filename or filename_from_url(url)
        self.filename = sanitize_filename(filename or filename_from_url(url))
        self.icon_url = icon_url
        self.source = source
        self.page = page
        self.dest = Path()
        self.size = 0
        self.downloaded = 0
        self.status = "queued"
        self.error = ""
        self.probed = False
        self.supports_range = False
        self.segments: list[Segment] = []
        self.created_at = time.time()

        self._lock = threading.RLock()
        self._pause = threading.Event()
        self._cancel = threading.Event()
        self._abort = threading.Event()
        self._thread: threading.Thread | None = None
        self._remove_requested = False
        self._worker_error = ""
        self._range_broken = False

    # ---------- properties ----------
    @property
    def part_path(self) -> Path:
        return part_path_for(self.dest)

    @property
    def is_active(self) -> bool:
        return self.status in ("probing", "downloading", "pausing")

    @property
    def can_resume(self) -> bool:
        alive = self._thread is not None and self._thread.is_alive()
        return self.status in ("paused", "failed") and not alive

    def read_progress(self) -> tuple[int, int, str, str]:
        with self._lock:
            return self.downloaded, self.size, self.status, self.error

    def fraction(self) -> float:
        with self._lock:
            if self.size <= 0:
                return 0.0
            return min(1.0, self.downloaded / self.size)

    # ---------- lifecycle ----------
    def start(self) -> bool:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return False
            if self.status not in ("queued", "paused", "failed"):
                return False
            self._cancel.clear()
            self._pause.clear()
            self._abort.clear()
            self._worker_error = ""
            self._range_broken = False
            self.error = ""
            self.status = "probing" if not self.probed else "downloading"
        self.state_changed.emit(self)
        self._thread = threading.Thread(
            target=self._run, name=f"DomeDownload-{self.id[:6]}", daemon=True
        )
        self._thread.start()
        return True

    def pause(self) -> None:
        if self.status in ("probing", "downloading"):
            self._pause.set()
            self.status = "pausing"
            self.state_changed.emit(self)

    def resume(self) -> None:
        if not self.can_resume:
            return
        self.status = "queued"
        self.state_changed.emit(self)

    def retry(self) -> None:
        if self.status == "failed" and self.can_resume:
            self.segments = []
            self.downloaded = 0
            self.probed = False
            self.status = "queued"
            self.state_changed.emit(self)

    def request_remove(self) -> None:
        self._remove_requested = True
        self._cancel.set()
        if self._thread is None or not self._thread.is_alive():
            self._cleanup_files(remove_partial=True)

    def _cleanup_files(self, remove_partial: bool) -> None:
        try:
            if remove_partial and self.part_path.exists():
                self.part_path.unlink(missing_ok=True)
        except OSError:
            log.warning("无法删除临时文件 %s", self.part_path, exc_info=True)
        if self.status != "completed":
            try:
                (task_store_dir() / f"{self.id}.json").unlink(missing_ok=True)
            except OSError:
                pass

    def _thread_main_done(self) -> None:
        if self._remove_requested:
            self._cleanup_files(remove_partial=True)

    # ---------- worker ----------
    def _run(self) -> None:
        try:
            if self._cancel.is_set():
                return
            if not self.probed:
                self._probe()
            if self._cancel.is_set():
                return
            if self._pause.is_set():
                self._set_status("paused")
                return
            if self.size > 0 and self.supports_range:
                self._download_segmented()
            else:
                self._download_single()
        except DownloadError as exc:
            self._fail(str(exc))
        except Exception as exc:  # noqa: BLE001 - 网络线程兜底
            log.exception("下载任务异常: %s", self.url)
            self._fail(f"下载失败：{exc}")
        finally:
            self._thread_main_done()

    def _probe(self) -> None:
        self._set_status("probing")
        headers = {
            "User-Agent": USER_AGENT,
            "Accept-Encoding": "identity",
            "Range": "bytes=0-0",
        }
        try:
            with requests.get(
                self.url,
                headers=headers,
                stream=True,
                timeout=TIMEOUT,
                allow_redirects=True,
            ) as resp:
                if self._pause.is_set() or self._cancel.is_set():
                    return
                if resp.status_code >= 400:
                    raise DownloadError(f"服务器返回 HTTP {resp.status_code}")
                self.resolved_url = resp.url or self.url
                if resp.status_code == 206:
                    content_range = resp.headers.get("Content-Range", "")
                    match = re.search(r"/(\d+)\s*$", content_range)
                    if match:
                        self.size = int(match.group(1))
                        self.supports_range = self.size > 0
                else:
                    length = resp.headers.get("Content-Length", "")
                    if length.isdigit():
                        self.size = int(length)
                    self.supports_range = False
                disposition = _parse_content_disposition(
                    resp.headers.get("Content-Disposition", "")
                )
                if disposition and not self.filename:
                    self.filename = disposition
        except DownloadError:
            raise
        except requests.RequestException as exc:
            raise DownloadError(f"连接失败：{exc}") from exc

        if self.size == 0:
            # 极少见：服务器不返回长度，单连接流式下载。
            self.supports_range = False
        self.probed = True
        if self._pause.is_set():
            self._set_status("paused")
        else:
            self._set_status("downloading")

    def _prepare_segments(self) -> None:
        if self.segments and sum(seg.length for seg in self.segments) == self.size:
            self.downloaded = sum(seg.done for seg in self.segments)
            return
        if self.size <= 0:
            self.segments = []
            self.downloaded = 0
            return
        if self.size >= 8 * 1024 * 1024:
            count = SEGMENT_COUNT
        elif self.size >= 1024 * 1024:
            count = 4
        else:
            count = 1
        chunk = self.size // count
        segments: list[Segment] = []
        for index in range(count):
            start = index * chunk
            end = self.size if index == count - 1 else (index + 1) * chunk
            segments.append(Segment(start, end))
        self.segments = segments
        self.downloaded = 0

    def _ensure_part_file(self) -> None:
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        part = self.part_path
        reset = True
        if part.exists():
            try:
                reset = part.stat().st_size != self.size
            except OSError:
                reset = True
        if reset:
            with open(part, "wb") as handle:
                handle.truncate(self.size)
            self.downloaded = 0
            for seg in self.segments:
                seg.done = 0

    def _download_segmented(self) -> None:
        self._prepare_segments()
        self._ensure_part_file()
        self._set_status("downloading")
        workers = [
            threading.Thread(
                target=self._segment_worker,
                args=(segment,),
                daemon=True,
                name=f"{self.id[:6]}-seg",
            )
            for segment in self.segments
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()

        if self._remove_requested or self._cancel.is_set():
            return
        if self._pause.is_set():
            self.downloaded = sum(seg.done for seg in self.segments)
            self._set_status("paused")
            return
        if self._worker_error:
            raise DownloadError(self._worker_error)
        if self._range_broken:
            self.segments = []
            self.downloaded = 0
            self.supports_range = False
            self._download_single()
            return
        if not all(seg.finished for seg in self.segments):
            raise DownloadError("部分分段未完成，请重试")
        self.downloaded = self.size
        self._finalize()

    def _segment_worker(self, segment: Segment) -> None:
        attempt = 0
        while not self._cancel.is_set() and not self._pause.is_set() and not self._abort.is_set():
            try:
                remaining = segment.length - segment.done
                if remaining <= 0:
                    return
                start = segment.start + segment.done
                headers = {
                    "User-Agent": USER_AGENT,
                    "Accept-Encoding": "identity",
                    "Range": f"bytes={start}-{segment.end - 1}",
                }
                with requests.get(
                    self.resolved_url,
                    headers=headers,
                    stream=True,
                    timeout=TIMEOUT,
                    allow_redirects=True,
                ) as resp:
                    if resp.status_code == 200 and len(self.segments) > 1:
                        self._range_broken = True
                        self._abort.set()
                        return
                    if resp.status_code not in (200, 206):
                        raise DownloadError(f"服务器返回 HTTP {resp.status_code}")
                    with open(self.part_path, "r+b", buffering=0) as handle:
                        handle.seek(start)
                        for chunk in resp.iter_content(CHUNK_SIZE):
                            if self._cancel.is_set() or self._pause.is_set() or self._abort.is_set():
                                return
                            if not chunk:
                                continue
                            remaining = segment.length - segment.done
                            if remaining <= 0:
                                return
                            if len(chunk) > remaining:
                                chunk = chunk[:remaining]
                            handle.write(chunk)
                            with self._lock:
                                segment.done += len(chunk)
                                self.downloaded = sum(seg.done for seg in self.segments)
                if segment.finished:
                    return
                if attempt == 0:
                    raise DownloadError("连接提前结束")
            except (DownloadError, requests.RequestException, OSError) as exc:
                if self._cancel.is_set() or self._pause.is_set() or self._abort.is_set():
                    return
                attempt += 1
                if attempt >= MAX_RETRIES:
                    with self._lock:
                        self._worker_error = f"分段下载失败：{exc}"
                    self._abort.set()
                    return
                time.sleep(1.0 * attempt)

    def _download_single(self) -> None:
        self._set_status("downloading")
        self.dest.parent.mkdir(parents=True, exist_ok=True)
        part = self.part_path
        headers = {"User-Agent": USER_AGENT, "Accept-Encoding": "identity"}
        existing = 0
        if self.supports_range and part.exists() and self.size > 0:
            existing = min(part.stat().st_size, self.size)
        try:
            with requests.get(
                self.resolved_url,
                headers=headers,
                stream=True,
                timeout=TIMEOUT,
                allow_redirects=True,
            ) as resp:
                resp.raise_for_status()
                if self.size <= 0:
                    length = resp.headers.get("Content-Length", "")
                    if length.isdigit():
                        self.size = int(length)
                mode = "r+b" if existing else "wb"
                with open(part, mode, buffering=0) as handle:
                    if existing:
                        handle.seek(existing)
                        handle.truncate(self.size)
                    with self._lock:
                        self.downloaded = existing
                    for chunk in resp.iter_content(CHUNK_SIZE):
                        if self._cancel.is_set():
                            return
                        if self._pause.is_set():
                            self._set_status("paused")
                            return
                        if not chunk:
                            continue
                        handle.write(chunk)
                        with self._lock:
                            self.downloaded += len(chunk)
            if self._pause.is_set():
                self._set_status("paused")
                return
            if self.size > 0 and self.downloaded < self.size:
                raise DownloadError("连接提前结束，文件不完整")
            if self.size <= 0:
                self.size = self.downloaded
            self._finalize()
        except requests.RequestException as exc:
            if self._pause.is_set():
                self._set_status("paused")
                return
            raise DownloadError(f"下载失败：{exc}") from exc

    def _finalize(self) -> None:
        if not self.part_path.exists():
            raise DownloadError("临时文件不存在")
        try:
            if self.dest.exists():
                self.dest = unique_path(self.dest.parent, self.dest.name)
            os.replace(self.part_path, self.dest)
        except OSError as exc:
            raise DownloadError(f"保存文件失败：{exc}") from exc
        with self._lock:
            self.downloaded = self.size or self.downloaded
            self.status = "completed"
            self.error = ""
        self.state_changed.emit(self)
        self.finished.emit(self, True)

    def _set_status(self, status: str) -> None:
        with self._lock:
            if self._cancel.is_set() and status not in ("paused", "canceled"):
                return
            self.status = status
        self.state_changed.emit(self)

    def _fail(self, message: str) -> None:
        if self._remove_requested:
            return
        with self._lock:
            self.status = "failed"
            self.error = message
        self.state_changed.emit(self)
        self.finished.emit(self, False)

    # ---------- persistence ----------
    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "id": self.id,
                "url": self.url,
                "resolved_url": self.resolved_url,
                "name": self.name,
                "filename": self.filename,
                "dest": str(self.dest),
                "icon_url": self.icon_url,
                "source": self.source,
                "page": self.page,
                "size": self.size,
                "downloaded": self.downloaded,
                "status": self.status,
                "error": self.error,
                "probed": self.probed,
                "supports_range": self.supports_range,
                "segments": [seg.to_list() for seg in self.segments],
                "created_at": self.created_at,
            }

    @classmethod
    def from_snapshot(cls, data: dict[str, Any]) -> DownloadTask:
        task = cls(
            url=data.get("url", ""),
            name=data.get("name", ""),
            filename=data.get("filename", ""),
            icon_url=data.get("icon_url", ""),
            source=data.get("source", ""),
            page=data.get("page", ""),
            task_id=data.get("id"),
        )
        task.resolved_url = data.get("resolved_url") or task.url
        task.dest = Path(data.get("dest") or "")
        task.size = int(data.get("size") or 0)
        task.downloaded = int(data.get("downloaded") or 0)
        task.status = data.get("status", "paused")
        if task.status in ("downloading", "probing", "queued", "pausing"):
            task.status = "paused"
        task.error = data.get("error", "")
        task.probed = bool(data.get("probed"))
        task.supports_range = bool(data.get("supports_range"))
        task.segments = [Segment.from_list(value) for value in data.get("segments", [])]
        task.created_at = float(data.get("created_at") or time.time())
        if task.segments:
            task.downloaded = sum(seg.done for seg in task.segments)
        return task


class DownloadManager(QObject):
    tasks_changed = Signal()
    task_added = Signal(object)
    task_state_changed = Signal(object)
    task_finished = Signal(object, bool)
    active_count_changed = Signal(int)

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._settings = QSettings()
        self.download_dir = Path(
            self._settings.value("download_dir", str(default_download_dir()))
        )
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self.tasks: list[DownloadTask] = []
        self._pumping = False
        self._shutting_down = False
        self._load()
        self._persist_timer = QTimer(self)
        self._persist_timer.setInterval(1500)
        self._persist_timer.timeout.connect(self.save_all)
        self._persist_timer.start()
        self._pump()

    # ---------- query ----------
    def active_count(self) -> int:
        return sum(1 for task in self.tasks if task.is_active)

    def unfinished_count(self) -> int:
        return sum(
            1
            for task in self.tasks
            if task.status in ("queued", "probing", "downloading", "pausing", "paused", "failed")
        )

    def has_completed(self) -> bool:
        return any(task.status == "completed" for task in self.tasks)

    # ---------- operations ----------
    def add(
        self,
        url: str,
        name: str = "",
        filename: str = "",
        icon_url: str = "",
        source: str = "",
        page: str = "",
    ) -> DownloadTask | None:
        if not url:
            return None
        filename = sanitize_filename(filename or filename_from_url(url))
        dest = unique_path(self.download_dir, filename)
        task = DownloadTask(
            url=url,
            name=name,
            filename=dest.name,
            icon_url=icon_url,
            source=source,
            page=page,
        )
        task.dest = dest
        self._wire(task)
        self.tasks.insert(0, task)
        self._save_task(task)
        self.tasks_changed.emit()
        self.task_added.emit(task)
        self.active_count_changed.emit(self.active_count())
        self._pump()
        return task

    def pause(self, task: DownloadTask) -> None:
        task.pause()
        self._save_task(task)

    def resume(self, task: DownloadTask) -> None:
        task.resume()
        self._save_task(task)
        self._pump()

    def retry(self, task: DownloadTask) -> None:
        task.retry()
        self._save_task(task)
        self._pump()

    def remove(self, task: DownloadTask) -> None:
        task.request_remove()
        if task in self.tasks:
            self.tasks.remove(task)
        try:
            (task_store_dir() / f"{task.id}.json").unlink(missing_ok=True)
        except OSError:
            pass
        self.tasks_changed.emit()
        self.active_count_changed.emit(self.active_count())
        self._pump()

    def clear_completed(self) -> None:
        completed = [task for task in self.tasks if task.status == "completed"]
        if not completed:
            return
        for task in completed:
            self.tasks.remove(task)
            try:
                (task_store_dir() / f"{task.id}.json").unlink(missing_ok=True)
            except OSError:
                pass
        self.tasks_changed.emit()
        self.active_count_changed.emit(self.active_count())

    def set_download_dir(self, path: str) -> None:
        if not path:
            return
        self.download_dir = Path(path)
        self.download_dir.mkdir(parents=True, exist_ok=True)
        self._settings.setValue("download_dir", str(self.download_dir))

    def open_folder(self, path: Path | str | None = None) -> None:
        target = Path(path) if path else self.download_dir
        if target.is_file():
            self._reveal(target)
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def open_file(self, task: DownloadTask) -> None:
        if task.dest.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(task.dest)))
        else:
            self.open_folder(task.dest.parent)

    @staticmethod
    def _reveal(path: Path) -> None:
        if sys.platform == "win32":
            try:
                subprocess.Popen(
                    ["explorer", "/select,", str(path)],
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
                return
            except OSError:
                pass
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path.parent)))

    # ---------- internals ----------
    def _wire(self, task: DownloadTask) -> None:
        task.state_changed.connect(self._on_state_changed)
        task.finished.connect(self._on_finished)

    def _on_state_changed(self, task: DownloadTask) -> None:
        if task not in self.tasks:
            return
        self._save_task(task)
        self.task_state_changed.emit(task)
        self.active_count_changed.emit(self.active_count())
        if task.status in ("paused", "failed", "completed"):
            self._pump()

    def _on_finished(self, task: DownloadTask, ok: bool) -> None:
        if task not in self.tasks:
            return
        self._save_task(task)
        self.task_finished.emit(task, ok)
        self._pump()

    def _pump(self) -> None:
        if self._pumping or self._shutting_down:
            return
        self._pumping = True
        try:
            active = self.active_count()
            for task in self.tasks:
                if active >= MAX_ACTIVE_TASKS:
                    break
                if task.status == "queued" and task.start():
                    active += 1
        finally:
            self._pumping = False

    def _save_task(self, task: DownloadTask) -> None:
        if task not in self.tasks or self._shutting_down:
            return
        target = task_store_dir() / f"{task.id}.json"
        temp = target.with_suffix(".tmp")
        try:
            temp.write_text(
                json.dumps(task.snapshot(), ensure_ascii=False, indent=1),
                encoding="utf-8",
            )
            os.replace(temp, target)
        except OSError:
            log.warning("保存任务状态失败 %s", target, exc_info=True)

    def save_all(self) -> None:
        for task in list(self.tasks):
            if task.status in ("queued", "probing", "downloading", "pausing", "paused", "failed"):
                self._save_task(task)

    def _load(self) -> None:
        for path in sorted(task_store_dir().glob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                task = DownloadTask.from_snapshot(data)
            except (OSError, ValueError, TypeError):
                log.warning("跳过损坏的任务状态 %s", path, exc_info=True)
                continue
            if not task.url or not task.dest:
                path.unlink(missing_ok=True)
                continue
            if task.status == "completed":
                if not task.dest.exists():
                    path.unlink(missing_ok=True)
                    continue
            elif task.part_path.exists():
                if task.segments:
                    task.downloaded = sum(seg.done for seg in task.segments)
            else:
                task.status = "failed"
                task.error = "临时文件不存在，点击重试重新下载"
                task.downloaded = 0
                task.segments = []
                task.probed = False
            self._wire(task)
            self.tasks.append(task)
        self.tasks.sort(key=lambda item: item.created_at, reverse=True)

    def shutdown(self) -> None:
        self._shutting_down = False
        self.save_all()
        self._shutting_down = True
        for task in self.tasks:
            if task.is_active:
                task.pause()

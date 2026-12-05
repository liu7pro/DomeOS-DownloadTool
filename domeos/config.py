from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "DomeOS 下载器"
APP_ID = "DomeOS-DownloadTool"
APP_VERSION = "2.0.0"
APP_TAGLINE = "安全 · 高速 · 免费的下载体验"
ORG_NAME = "DomeOS Team"
ORG_DOMAIN = "DomeOS"

WEBSITE_URL = "https://liu7pro.github.io/DomeOS-Team/"
BILIBILI_URL = "https://space.bilibili.com/1995157657"
GITHUB_URL = "https://github.com/liu7pro/DomeOS-DownloadTool"
DOMEOS_AI_URL = (
    "https://github.com/liu7pro/DomeOS-AI-Agent-with-WinUI-3/releases/"
    "download/DateofBirth/DomeOS-AI-Setup-4.0.exe"
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36 DomeOS-DownloadTool/2.0"
)

SEGMENT_COUNT = 8
MAX_ACTIVE_TASKS = 2


def app_root() -> Path:
    """资源根目录（PyInstaller 解包目录或源码目录）。"""
    bundled = getattr(sys, "_MEIPASS", None)
    if bundled:
        return Path(bundled)
    return Path(__file__).resolve().parent.parent


def asset_path(name: str) -> Path:
    return app_root() / "assets" / name


def data_path(name: str) -> Path:
    return app_root() / "data" / name


def user_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    root = Path(base) / APP_ID if base else Path.home() / ".domeos-downloadtool"
    root.mkdir(parents=True, exist_ok=True)
    return root


def cache_dir() -> Path:
    path = user_data_dir() / "cache" / "icons"
    path.mkdir(parents=True, exist_ok=True)
    return path


def task_store_dir() -> Path:
    path = user_data_dir() / "tasks"
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_dir() -> Path:
    path = user_data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_download_dir() -> Path:
    downloads = Path.home() / "Downloads"
    path = downloads / "DomeOS"
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        path = Path.home() / "DomeOS-Downloads"
        path.mkdir(parents=True, exist_ok=True)
    return path

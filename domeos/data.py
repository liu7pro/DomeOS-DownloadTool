from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlparse

from .config import data_path


@dataclass(frozen=True)
class Item:
    name: str
    url: str
    page: str
    size: str
    icon: str
    icon_key: str
    filename: str
    source: str
    category: str
    direct: bool
    official: str


@dataclass
class Category:
    key: str
    name: str
    items: list[Item] = field(default_factory=list)


@dataclass
class Catalog:
    key: str
    title: str
    subtitle: str
    source_label: str
    categories: list[Category]
    items: list[Item]


def _load_json(filename: str) -> dict:
    with data_path(filename).open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _ext_from_url(url: str) -> str:
    path = urlparse(url).path
    suffix = Path(unquote(path)).suffix.lower()
    if suffix and len(suffix) <= 6:
        return suffix
    return ".exe"


def _filename_for(name: str, url: str) -> str:
    base = re.sub(r'[\\/:*?"<>|]+', "_", name).strip() or "download"
    ext = _ext_from_url(url)
    if base.lower().endswith(ext):
        return base
    return f"{base}{ext}"


def _is_http(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


@lru_cache(maxsize=1)
def software_360() -> Catalog:
    raw = _load_json("apps.json")
    categories: list[Category] = []
    all_items: list[Item] = []
    for key, block in raw.items():
        items = [
            Item(
                name=entry.get("name", "未命名"),
                url=entry.get("url", ""),
                page=entry.get("page", ""),
                size=entry.get("size", ""),
                icon=entry.get("icon", ""),
                icon_key="",
                filename=_filename_for(entry.get("name", "download"), entry.get("url", "")),
                source="360 软件宝库",
                category=key,
                direct=True,
                official=entry.get("page", "") if _is_http(entry.get("page", "")) else "",
            )
            for entry in block.get("items", [])
            if entry.get("url")
        ]
        categories.append(Category(key=key, name=block.get("name", key), items=items))
        if key == "qbfl":
            all_items = items
    if not all_items:
        all_items = [item for category in categories for item in category.items]
    return Catalog(
        key="360",
        title="360 软件宝库",
        subtitle="22 个分类 · 官方下载地址",
        source_label="360 软件宝库",
        categories=categories,
        items=all_items,
    )


@lru_cache(maxsize=1)
def software_huorong() -> Catalog:
    raw = _load_json("huorong.json")
    categories: list[Category] = []
    all_items: list[Item] = []
    for key, block in raw.items():
        items = [
            Item(
                name=entry.get("name", "未命名"),
                url=entry.get("url", ""),
                page=entry.get("page", ""),
                size=entry.get("size", ""),
                icon=entry.get("icon", ""),
                icon_key="",
                filename=entry.get("filename")
                or _filename_for(entry.get("name", "download"), entry.get("url", "")),
                source="火绒软件商店",
                category=key,
                direct=True,
                official=entry.get("page", "") if _is_http(entry.get("page", "")) else "",
            )
            for entry in block.get("items", [])
            if entry.get("url")
        ]
        categories.append(Category(key=key, name=block.get("name", key), items=items))
        if key == "all":
            all_items = items
    if not all_items:
        all_items = [item for category in categories for item in category.items]
    return Catalog(
        key="huorong",
        title="火绒软件商店",
        subtitle="19 个分类 · 官方直链",
        source_label="火绒软件商店",
        categories=categories,
        items=all_items,
    )


@lru_cache(maxsize=1)
def software_catalogs() -> dict[str, Catalog]:
    return {"360": software_360(), "huorong": software_huorong()}


def _system_catalog(filename: str, key: str, title: str, subtitle: str) -> Catalog:
    raw = _load_json(filename)
    categories: list[Category] = []
    all_items: list[Item] = []
    for category_key, block in raw.items():
        items = []
        for entry in block.get("items", []):
            url = entry.get("url", "")
            filename_value = entry.get("filename", "")
            direct = bool(filename_value) and _is_http(url)
            items.append(
                Item(
                    name=entry.get("name", "未命名"),
                    url=url,
                    page=entry.get("page", ""),
                    size=entry.get("size", ""),
                    icon=entry.get("icon", ""),
                    icon_key=entry.get("icon_key", "download"),
                    filename=filename_value,
                    source=entry.get("page", ""),
                    category=category_key,
                    direct=direct,
                    official=url if not direct and _is_http(url) else "",
                )
            )
        categories.append(Category(key=category_key, name=block.get("name", category_key), items=items))
        if category_key == "all":
            all_items = items
    if not all_items:
        all_items = [item for category in categories for item in category.items]
    return Catalog(
        key=key,
        title=title,
        subtitle=subtitle,
        source_label=title,
        categories=categories,
        items=all_items,
    )


@lru_cache(maxsize=1)
def system_catalogs() -> dict[str, Catalog]:
    return {
        "windows": _system_catalog(
            "windows.json", "windows", "Windows 系统", "原版系统镜像 · 微软官方渠道"
        ),
        "linux": _system_catalog(
            "linux.json", "linux", "Linux 发行版", "主流发行版官方 ISO · 支持断点续传"
        ),
        "pe": _system_catalog(
            "pe.json", "pe", "PE 工具箱", "装机维护必备 · 官方镜像直链"
        ),
    }


def unique_urls(items: list[Item]) -> list[Item]:
    seen: set[str] = set()
    result: list[Item] = []
    for item in items:
        if item.url in seen:
            continue
        seen.add(item.url)
        result.append(item)
    return result


def library_totals() -> tuple[int, int, int]:
    software = len(software_360().items) + len(software_huorong().items)
    systems = sum(len(unique_urls(catalog.items)) for catalog in system_catalogs().values())
    categories = len(software_360().categories) + len(software_huorong().categories)
    return software, systems, categories

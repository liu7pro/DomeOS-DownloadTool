from __future__ import annotations

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .. import icons
from ..config import (
    APP_VERSION,
    BILIBILI_URL,
    DOMEOS_AI_URL,
    GITHUB_URL,
    WEBSITE_URL,
)
from ..widgets import Card, IconBox, PageHeader, make_button


class FeatureCard(QFrame):
    def __init__(
        self,
        icon_name: str,
        title: str,
        description: str,
        fg: str,
        bg: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setObjectName("Card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 15, 16, 15)
        layout.setSpacing(7)
        layout.addWidget(IconBox(icon_name, 38, fg, bg))
        title_label = QLabel(title)
        title_label.setStyleSheet("font-size: 13px; font-weight: 600; color: #0F172A;")
        layout.addWidget(title_label)
        desc = QLabel(description)
        desc.setObjectName("Muted")
        desc.setWordWrap(True)
        layout.addWidget(desc)
        layout.addStretch(1)


class AboutPage(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("PageRoot")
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
        layout.setSpacing(16)

        layout.addWidget(PageHeader("关于软件", "简洁 · 快速 · 值得信赖"))

        brand_card = Card()
        brand_layout = QHBoxLayout(brand_card)
        brand_layout.setContentsMargins(24, 22, 24, 22)
        brand_layout.setSpacing(18)

        logo = QLabel()
        logo.setPixmap(icons.brand_pixmap(72))
        logo.setFixedSize(72, 72)
        brand_layout.addWidget(logo)

        brand_text = QVBoxLayout()
        brand_text.setSpacing(5)
        title_row = QHBoxLayout()
        title_row.setSpacing(8)
        name = QLabel("DomeOS 下载器")
        name.setStyleSheet("font-size: 21px; font-weight: 700; color: #0F172A;")
        title_row.addWidget(name)
        version = QLabel(f"v{APP_VERSION}")
        version.setStyleSheet(
            "background: #EFF6FF; color: #2563EB; border-radius: 8px;"
            "padding: 2px 8px; font-size: 10px; font-weight: 600;"
        )
        title_row.addWidget(version)
        title_row.addStretch(1)
        brand_text.addLayout(title_row)
        description = QLabel(
            "安全、高速、免费的软件与系统镜像下载工具。"
            "内置多连接分段下载器，支持断点续传，让每一次获取都更简单。"
        )
        description.setObjectName("Secondary")
        description.setWordWrap(True)
        brand_text.addWidget(description)
        tags = QHBoxLayout()
        tags.setSpacing(6)
        for text in ("轻量重构", "Setup 安装版", "Python + PySide6"):
            tag = QLabel(text)
            tag.setStyleSheet(
                "background: #F1F5FB; color: #64748B; border-radius: 7px;"
                "padding: 3px 8px; font-size: 10px;"
            )
            tags.addWidget(tag)
        tags.addStretch(1)
        brand_text.addLayout(tags)
        brand_layout.addLayout(brand_text, 1)

        buttons = QVBoxLayout()
        buttons.setSpacing(8)
        github_button = make_button("GitHub 仓库", "primary", "github")
        github_button.clicked.connect(lambda: self._open(GITHUB_URL))
        space_button = make_button("B站空间", "ghost", "bilibili")
        space_button.clicked.connect(lambda: self._open(BILIBILI_URL))
        buttons.addWidget(github_button)
        buttons.addWidget(space_button)
        brand_layout.addLayout(buttons)
        layout.addWidget(brand_card)

        features = QHBoxLayout()
        features.setSpacing(12)
        features.addWidget(
            FeatureCard("bolt", "高速下载", "8 线程分段请求，充分跑满可用带宽", "#B45309", "#FFFBEB")
        )
        features.addWidget(
            FeatureCard("refresh", "断点续传", "暂停 / 继续不丢进度，失败可重试", "#2563EB", "#EFF6FF")
        )
        features.addWidget(
            FeatureCard("grid", "海量资源", "2,000+ 软件条目，42 个分类", "#0E7490", "#ECFEFF")
        )
        features.addWidget(
            FeatureCard("monitor", "系统镜像", "Windows / Linux / PE 工具一站获取", "#7C3AED", "#F5F3FF")
        )
        layout.addLayout(features)

        performance_card = Card()
        perf_layout = QVBoxLayout(performance_card)
        perf_layout.setContentsMargins(22, 18, 22, 18)
        perf_layout.setSpacing(12)
        perf_title_row = QHBoxLayout()
        perf_title = QLabel("2.0 性能重构")
        perf_title.setObjectName("SectionTitle")
        perf_title_row.addWidget(perf_title)
        perf_hint = QLabel("针对原版启动慢、滚动卡顿的专项优化")
        perf_hint.setObjectName("SectionHint")
        perf_title_row.addWidget(perf_hint)
        perf_title_row.addStretch(1)
        perf_layout.addLayout(perf_title_row)

        bullets = QGridLayout()
        bullets.setHorizontalSpacing(26)
        bullets.setVerticalSpacing(12)
        items = [
            ("秒开启动", "Onefile 改为 onedir + Setup 安装包，不再每次解压 50MB"),
            ("虚拟列表", "软件库改为虚拟化绘制，2,000+ 条目滚动依旧顺滑"),
            ("图标缓存", "网络图标异步加载并写入磁盘缓存，严格限制并发"),
            ("轻量界面", "移除大面积阴影与常驻动画，降低重绘开销"),
        ]
        for index, (title_text, desc_text) in enumerate(items):
            item = QHBoxLayout()
            item.setSpacing(9)
            item.addWidget(IconBox("check", 24, "#059669", "#ECFDF5"))
            text_box = QVBoxLayout()
            text_box.setSpacing(1)
            item_title = QLabel(title_text)
            item_title.setStyleSheet("font-size: 12px; font-weight: 600; color: #0F172A;")
            item_desc = QLabel(desc_text)
            item_desc.setObjectName("Muted")
            item_desc.setWordWrap(True)
            text_box.addWidget(item_title)
            text_box.addWidget(item_desc)
            item.addLayout(text_box, 1)
            bullets.addLayout(item, index // 2, index % 2)
        perf_layout.addLayout(bullets)
        layout.addWidget(performance_card)

        team_card = Card()
        team_layout = QVBoxLayout(team_card)
        team_layout.setContentsMargins(22, 18, 22, 18)
        team_layout.setSpacing(12)
        team_row = QHBoxLayout()
        team_row.setSpacing(12)
        team_row.addWidget(IconBox("sparkle", 42, "#2563EB", "#EFF6FF"))
        team_text = QVBoxLayout()
        team_text.setSpacing(3)
        team_title = QLabel("DomeOS Team")
        team_title.setObjectName("SectionTitle")
        team_text.addWidget(team_title)
        team_desc = QLabel(
            "由爱好者组成的小团队，专注于把常用的系统镜像、实用软件与下载能力"
            "整合进一个轻量的桌面工具。感谢每一位使用与反馈的朋友。"
        )
        team_desc.setObjectName("Secondary")
        team_desc.setWordWrap(True)
        team_text.addWidget(team_desc)
        team_row.addLayout(team_text, 1)
        team_layout.addLayout(team_row)

        links = QHBoxLayout()
        links.setSpacing(8)
        for text, icon_name, url in (
            ("GitHub", "github", GITHUB_URL),
            ("官方网站", "globe", WEBSITE_URL),
            ("B站空间", "bilibili", BILIBILI_URL),
            ("DomeOS AI", "sparkle", DOMEOS_AI_URL),
        ):
            button = make_button(text, "ghost", icon_name)
            button.clicked.connect(lambda _=False, target=url: self._open(target))
            links.addWidget(button)
        links.addStretch(1)
        team_layout.addLayout(links)
        layout.addWidget(team_card)

        footer = QLabel(
            f"DomeOS 下载器 v{APP_VERSION}  ·  作者：苍穹吖ya  ·  "
            "本软件仅供学习交流使用，资源版权归原作者所有"
        )
        footer.setObjectName("Muted")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(footer)
        layout.addStretch(1)

    @staticmethod
    def _open(url: str) -> None:
        QDesktopServices.openUrl(QUrl(url))

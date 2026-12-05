# DomeOS 下载器

[![Build](https://github.com/liu7pro/DomeOS-DownloadTool/actions/workflows/build.yml/badge.svg)](https://github.com/liu7pro/DomeOS-DownloadTool/actions/workflows/build.yml)
[![Release](https://img.shields.io/github/v/release/liu7pro/DomeOS-DownloadTool)](https://github.com/liu7pro/DomeOS-DownloadTool/releases/latest)
[![License](https://img.shields.io/github/license/liu7pro/DomeOS-DownloadTool)](LICENSE)
[![Pages](https://img.shields.io/badge/%E4%BB%8B%E7%BB%8D%E9%A1%B5-GitHub%20Pages-2563eb)](https://liu7pro.github.io/DomeOS-DownloadTool/)

安全、高速、免费的软件与系统镜像下载工具。基于 Python + PySide6 重写的 2.0 版本，针对原版
「启动慢、滚动卡顿」做了系统性优化，并以标准的 Windows Setup 安装包分发。

> 项目名：`DomeOS-DownloadTool` · 应用名：`DomeOS 下载器`

## 界面预览

| 首页 | 软件宝库 |
| --- | --- |
| ![首页](docs/screenshots/home.png) | ![软件宝库](docs/screenshots/software.png) |

| 系统下载 | 关于软件 |
| --- | --- |
| ![系统下载](docs/screenshots/system.png) | ![关于软件](docs/screenshots/about.png) |

## 2.0 做了什么

原版是一个约 50 MB 的 PyInstaller **onefile** 程序，每次启动都要把 Qt 运行时解压到临时目录；
软件页还会一次性创建上千个带阴影的卡片控件，并同时发起大量图标请求。这是卡顿的主要来源。

| 原版问题 | 2.0 的处理 |
| --- | --- |
| onefile 每次启动解压约 50 MB | 改为 **onedir + Inno Setup 安装包**，启动直接加载，不再解压 |
| 上千个卡片控件同时创建、带阴影 | 软件列表改为 **QListView 虚拟化 + 自绘 delegate**，只绘制可见行 |
| 图标并发请求打满网络与 UI 线程 | 图标**异步加载**，最多 6 个并发，内存 + 磁盘双缓存 |
| 页面切换重建控件与过渡动画 | 页面常驻、即时切换，移除大面积阴影与常驻动画 |
| 滚动时反复解析 SVG | SVG 图标位图缓存，按尺寸/颜色复用 |

实测软件库 **1,994 条**数据（360 软件宝库 + 火绒软件商店，42 个分类）滚动流畅，内存与 CPU 占用明显低于原版。

## 功能

- **软件宝库**：1,994 条软件条目、42 个分类，支持软件源切换、分类筛选与实时搜索。
- **系统下载**：Windows 官方下载页、主流 Linux 发行版 ISO、PE 工具箱，共 32 个镜像/工具条目。
- **高速下载**：8 连接分段请求，自动预分配文件，尽量跑满带宽。
- **断点续传**：暂停 / 继续不丢进度；分段进度与任务状态持久化，退出重开后仍可继续。
- **下载管理**：队列、实时速度、剩余时间、打开文件/目录、失败重试、清除完成记录。
- **下载目录**：默认 `下载\DomeOS`，可在下载管理页随时更改。
- **轻量界面**：纯代码绘制 UI，无外部图片依赖；原生窗口，稳定且省资源。
- **安装包**：标准 Windows Setup，默认按用户安装（无需管理员权限），带卸载程序。

## 下载安装

前往 [Releases](https://github.com/liu7pro/DomeOS-DownloadTool/releases/latest) 下载：

```text
DomeOS-DownloadTool-Setup-2.0.0.exe
```

双击安装即可，支持简体中文 / English 安装向导。默认安装到当前用户目录，卸载可在
“设置 → 应用”或开始菜单中找到。

系统要求：Windows 10/11 x64。

## 本地开发

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

依赖：Python 3.10+、PySide6-Essentials 6.12、requests。

## 构建 Windows 安装包

需要：

- Windows 10/11 x64
- Python 3.12
- [Inno Setup 6](https://jrsoftware.org/isdl.php)（默认安装路径）

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build_windows.ps1
```

产物：

- `dist\DomeOS-DownloadTool\`：PyInstaller onedir 程序目录
- `release\DomeOS-DownloadTool-Setup-2.0.0.exe`：Setup 安装包

仓库已配置 GitHub Actions（`.github/workflows/build.yml`）：推送到 `main` 或创建 `v*` 标签时，
自动在 `windows-latest` 上构建并上传安装包；标签构建会自动创建 Release。

## 项目结构

```text
DomeOS-DownloadTool/
├── app.py                     # 应用入口
├── domeos/
│   ├── main_window.py         # 主窗口、侧边栏、页面路由
│   ├── theme.py               # 配色与 QSS
│   ├── icons.py               # SVG 图标与缓存
│   ├── data.py                # 数据加载与归一化
│   ├── downloader.py          # 分段下载、断点续传、任务持久化
│   ├── iconloader.py          # 网络图标异步加载与缓存
│   ├── widgets.py             # 通用控件
│   └── pages/                 # 首页 / 系统下载 / 软件宝库 / 下载管理 / 关于
├── data/                      # windows / linux / pe / apps / huorong 数据
├── assets/                    # 应用图标
├── installer/                 # Inno Setup 脚本与中文语言文件
├── scripts/build_windows.ps1  # 一键构建
└── DomeOS-DownloadTool.spec   # PyInstaller onedir 配置
```

## 说明

- 软件与镜像数据来自 360 软件宝库、火绒软件商店及官方站点，仅聚合公开的下载地址。
- 所有资源版权归原作者/厂商所有，本工具仅供学习交流使用。
- 下载任务状态保存在 `%LOCALAPPDATA%\DomeOS-DownloadTool`，图标缓存也位于该目录。

## License

[MIT](LICENSE) © 2026 DomeOS Team

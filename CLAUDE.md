# 壁纸日历 (Wallpaper Calendar)

## 项目愿景

一个跨平台桌面壁纸日历应用 -- 以月历视图直观地为每一天（或每半天）安排专属壁纸，软件按时自动切换。支持 Windows / macOS / Linux (GNOME/KDE/XFCE)。

## 架构总览

```
main.py                    入口：QApplication 初始化、单实例检查、全局异常捕获
  |
  +-- Database             SQLite 持久层（日程 + 设置）
  +-- WallpaperScheduler   QTimer 驱动的后台调度器，每 30 秒检查并切换壁纸
  +-- MainWindow           QMainWindow 主窗口，组装所有 UI 组件
        +-- ImagePoolPanel     左侧图片池面板（文件夹选择 + 缩略图列表 + 拖拽）
        +-- CalendarView       右侧月历视图（自绘格子、拖拽排程、右键菜单）
        +-- SettingsDialog     模态设置对话框（切换模式/时间/兜底策略）
        +-- SystemTray         系统托盘（最小化驻留、右键菜单）
```

**核心数据流**：用户拖拽图片到日历格子 -> Database 持久化 -> Scheduler 检测变化 -> wallpaper 模块跨平台设置桌面壁纸。

## 模块结构图

```mermaid
graph TD
    ROOT["wallpaper_calendar/"] --> MAIN["main.py<br/>入口"]
    ROOT --> APP["app/"]

    MAIN --> DB_INST["Database 实例化"]
    MAIN --> SCH_INST["WallpaperScheduler 实例化"]
    MAIN --> WIN_INST["MainWindow 实例化"]

    APP --> MW["main_window.py<br/>主窗口"]
    APP --> CV["calendar_view.py<br/>月历视图"]
    APP --> IP["image_pool.py<br/>图片池"]
    APP --> DB["database.py<br/>SQLite 数据层"]
    APP --> SCH["scheduler.py<br/>壁纸调度器"]
    APP --> SD["settings_dialog.py<br/>设置对话框"]
    APP --> WP["wallpaper.py<br/>跨平台壁纸切换"]

    MW --> CV
    MW --> IP
    MW --> SD
    CV --> DB
    IP --> DB
    SCH --> DB
    SCH --> WP
    SD --> DB

    click CV "./app/calendar_view.py" "查看月历视图模块"
    click IP "./app/image_pool.py" "查看图片池模块"
    click DB "./app/database.py" "查看数据库模块"
    click SCH "./app/scheduler.py" "查看调度器模块"
    click SD "./app/settings_dialog.py" "查看设置对话框模块"
    click WP "./app/wallpaper.py" "查看壁纸切换模块"
```

## 模块索引

| 模块路径 | 职责 | 关键类/函数 |
|---|---|---|
| `main.py` | 应用入口，初始化 QApplication、单实例检查、全局异常捕获 | `main()`, `exception_hook()` |
| `app/database.py` | SQLite 数据层，存储日程安排和应用设置 | `Database` |
| `app/scheduler.py` | 后台定时调度器，每 30 秒检查并切换壁纸 | `WallpaperScheduler` |
| `app/wallpaper.py` | 跨平台桌面壁纸设置（Win/Mac/Linux） | `set_wallpaper()`, `restore_default_wallpaper()` |
| `app/main_window.py` | QMainWindow 主窗口，组装图片池、日历、工具栏、系统托盘 | `MainWindow` |
| `app/calendar_view.py` | 自绘月历视图，支持拖拽排程和右键菜单 | `CalendarView`, `CalendarCell` |
| `app/image_pool.py` | 左侧图片池面板，缩略图列表和文件夹选择 | `ImagePoolPanel`, `ImageListWidget` |
| `app/settings_dialog.py` | 模态设置对话框，配置切换模式、时间和兜底策略 | `SettingsDialog` |

## 运行与开发

### 环境要求

- Python 3.10+
- PyQt6 >= 6.4.0

### 安装与运行

```bash
pip install -r requirements.txt
python main.py
```

### 打包为 exe (Windows)

```bash
# 一键打包（双击运行）
一键打包exe.bat
# 或手动
pip install pyinstaller
pyinstaller 壁纸日历.spec
# 输出: dist/壁纸日历.exe
```

### 数据存储

配置和数据库文件位于用户目录：
- Windows: `%USERPROFILE%\.wallpaper_calendar\wallpaper_calendar.db`
- Linux/macOS: `~/.wallpaper_calendar/wallpaper_calendar.db`

## 测试策略

当前项目未包含自动化测试文件。建议补充：
- `app/database.py` -- 单元测试 SQLite CRUD 操作
- `app/scheduler.py` -- 单元测试调度逻辑（mock time）
- `app/wallpaper.py` -- 跨平台壁纸设置的 mock 测试

## 编码规范

- **语言**：Python 3.10+，使用类型注解
- **UI 框架**：PyQt6，使用 Fusion 样式
- **配色方案**：深色主题，主色调 `#0d1b2a` / `#1a2a3a` / `#e94560`
- **日志**：使用 Python 标准 `logging` 模块
- **信号**：使用 `pyqtSignal` 实现组件间通信
- **数据持久化**：SQLite，通过 `Database` 类封装
- **单实例**：使用 `QSharedMemory` 防止重复启动

## AI 使用指引

- 修改 UI 样式时注意深色主题的配色一致性（`COLORS` 字典定义在 `calendar_view.py`）
- 新增功能时遵循现有的信号/槽通信模式
- 数据库 schema 变更需同步更新 `Database.initialize()` 中的建表语句
- 跨平台壁纸功能新增桌面环境支持时，参照 `wallpaper.py` 中的已有模式
- 打包配置修改需同步更新 `壁纸日历.spec` 和 `一键打包exe.bat`

## 变更记录 (Changelog)

| 时间 | 操作 | 说明 |
|---|---|---|
| 2026-05-09 14:23:45 | 初始化 | 创建根级 CLAUDE.md，扫描全部 8 个源码文件 |

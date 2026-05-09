[根目录](../CLAUDE.md) > **app**

# app 模块

壁纸日历应用的核心包，包含所有 UI 组件、数据层和业务逻辑。

## 模块职责

封装壁纸日历应用的全部功能：月历视图、图片池、调度器、壁纸切换、数据库和设置对话框。

## 目录结构

```
app/
  __init__.py              包初始化（仅含注释）
  main_window.py           主窗口，组装所有组件
  calendar_view.py         月历视图，自绘格子 + 拖拽排程
  image_pool.py            图片池面板，缩略图列表 + 文件夹选择
  database.py              SQLite 数据层
  scheduler.py             后台壁纸调度器
  wallpaper.py             跨平台壁纸设置
  settings_dialog.py       设置对话框
```

## 入口与启动

`app/` 包本身无独立入口。由 `main.py` 导入并实例化核心组件：

```python
from app.main_window import MainWindow
from app.database import Database
from app.scheduler import WallpaperScheduler

db = Database()
db.initialize()
scheduler = WallpaperScheduler(db)
window = MainWindow(db, scheduler)
```

## 对外接口

### Database (database.py)

| 方法 | 签名 | 说明 |
|---|---|---|
| `initialize()` | `() -> None` | 创建表结构，插入默认设置 |
| `get_setting()` | `(key: str, default=None) -> str` | 读取配置项 |
| `set_setting()` | `(key: str, value: str) -> None` | 写入配置项 |
| `get_all_settings()` | `() -> dict` | 获取全部配置 |
| `set_schedule()` | `(date_str: str, period: str, image_path: str) -> None` | 设置壁纸日程 |
| `remove_schedule()` | `(date_str: str, period: str) -> None` | 删除壁纸日程 |
| `get_schedule()` | `(date_str: str) -> dict` | 获取某天日程 `{period: image_path}` |
| `get_schedule_range()` | `(start: str, end: str) -> dict` | 获取日期范围内的所有日程 |
| `get_current_wallpaper()` | `() -> str | None` | 根据当前时间获取应显示的壁纸路径 |
| `get_all_scheduled_images()` | `() -> set` | 获取所有已安排的图片路径 |
| `batch_set_schedule()` | `(dates: list, period: str, image_path: str) -> None` | 批量设置日程 |
| `close()` | `() -> None` | 关闭数据库连接 |

### WallpaperScheduler (scheduler.py)

| 方法/信号 | 说明 |
|---|---|
| `start()` | 启动调度器，每 30 秒检查一次 |
| `stop()` | 停止调度器 |
| `apply_now(image_path)` | 立即应用指定壁纸 |
| `force_check()` | 强制立即检查并切换（重置上次切换状态） |
| `wallpaper_changed` 信号 | `pyqtSignal(str)` -- 壁纸切换成功时发出，参数为图片路径 |
| `status_updated` 信号 | `pyqtSignal(str)` -- 状态信息更新时发出 |

### wallpaper.py

| 函数 | 签名 | 说明 |
|---|---|---|
| `set_wallpaper()` | `(image_path: str) -> bool` | 根据操作系统设置桌面壁纸 |
| `restore_default_wallpaper()` | `() -> bool` | 恢复系统默认壁纸 |

### MainWindow (main_window.py)

| 方法/信号 | 说明 |
|---|---|
| `show_and_raise()` | 显示并激活主窗口（托盘双击调用） |
| `closeEvent()` | 重写关闭事件，最小化到托盘而非退出 |

### CalendarView (calendar_view.py)

| 方法/信号 | 说明 |
|---|---|
| `go_prev_month()` / `go_next_month()` / `go_today()` | 月份导航 |
| `set_mode(mode)` | 切换全天/半天模式 |
| `reload_schedule()` | 重新加载日程数据 |
| `schedule_changed` 信号 | `pyqtSignal(str, str, str)` -- 日程变更时发出 (date_str, period, image_path) |
| `schedule_removed` 信号 | `pyqtSignal(str, str)` -- 日程移除时发出 (date_str, period) |
| `date_clicked` 信号 | `pyqtSignal(date)` -- 日期格子被点击时发出 |

### ImagePoolPanel (image_pool.py)

| 方法/信号 | 说明 |
|---|---|
| `refresh_images()` | 扫描文件夹并刷新图片列表 |
| `get_selected_image()` | 获取当前选中的图片路径 |
| `set_folder(folder)` | 设置图片文件夹路径 |
| `image_folder_changed` 信号 | `pyqtSignal(str)` -- 文件夹切换时发出 |

### SettingsDialog (settings_dialog.py)

| 方法/信号 | 说明 |
|---|---|
| `settings_changed` 信号 | `pyqtSignal(dict)` -- 设置保存后发出 |

## 关键依赖与配置

### 外部依赖

| 包 | 版本要求 | 用途 |
|---|---|---|
| PyQt6 | >= 6.4.0 | GUI 框架（QtWidgets, QtCore, QtGui） |
| sqlite3 | 标准库 | 数据持久化 |
| ctypes | 标准库 | Windows API 调用 (SystemParametersInfoW) |
| subprocess | 标准库 | macOS/Linux 壁纸设置命令调用 |

### 内部依赖关系

```
main.py
  --> database.py (Database)
  --> scheduler.py (WallpaperScheduler) --> database.py, wallpaper.py
  --> main_window.py (MainWindow) --> image_pool.py, calendar_view.py,
      settings_dialog.py, database.py, scheduler.py
```

### 数据库 Schema

**schedule 表**
| 列名 | 类型 | 说明 |
|---|---|---|
| id | INTEGER PK | 自增主键 |
| date | TEXT | 日期 (YYYY-MM-DD) |
| period | TEXT | 时段: fullday / morning / afternoon |
| image_path | TEXT | 壁纸图片绝对路径 |
| created_at | TEXT | 创建时间 |

唯一约束: `(date, period)`

**settings 表**
| 列名 | 类型 | 说明 |
|---|---|---|
| key | TEXT PK | 配置键 |
| value | TEXT | 配置值 |

默认配置项:
- `image_folder`: 图片文件夹路径（空）
- `mode`: fullday / halfday
- `morning_time`: 08:00
- `afternoon_time`: 14:00
- `daily_switch_time`: 08:00
- `fallback`: keep / default / random

## 数据模型

### CalendarCell (calendar_view.py)

```python
class CalendarCell:
    date: date              # 日期
    is_current_month: bool  # 是否属于当前月份
    images: dict            # {period: image_path}
    is_today: bool          # 是否为今天
    rect: QRect             # 格子矩形（布局时计算）
```

## 测试与质量

当前无自动化测试。建议测试覆盖：
1. **database.py**: CRUD 操作、日期范围查询、默认设置初始化
2. **scheduler.py**: 模拟时间推进，验证切换逻辑和防重复机制
3. **wallpaper.py**: mock `ctypes`/`subprocess`，验证跨平台分支
4. **calendar_view.py**: 拖拽事件模拟、格子坐标计算

## 常见问题 (FAQ)

**Q: 数据库文件在哪里？**
A: `~/.wallpaper_calendar/wallpaper_calendar.db`

**Q: 支持哪些图片格式？**
A: `.jpg`, `.jpeg`, `.png`, `.bmp`, `.webp`, `.gif`

**Q: 如何恢复系统默认壁纸？**
A: 在设置对话框中选择兜底策略为"恢复系统默认壁纸"，或通过系统托盘菜单触发。

**Q: Linux 下壁纸设置不生效？**
A: 需要安装对应桌面环境的工具：GNOME 需要 `gsettings`，KDE 需要 `qdbus`，XFCE 需要 `xfconf-query`，或通用回退 `feh`。

## 相关文件清单

| 文件 | 说明 |
|---|---|
| `__init__.py` | 包初始化，仅含注释 |
| `main_window.py` | 主窗口，组装所有组件 |
| `calendar_view.py` | 月历视图，自绘格子 + 拖拽排程 |
| `image_pool.py` | 图片池面板 |
| `database.py` | SQLite 数据层 |
| `scheduler.py` | 后台壁纸调度器 |
| `wallpaper.py` | 跨平台壁纸设置 |
| `settings_dialog.py` | 设置对话框 |

## 变更记录 (Changelog)

| 时间 | 操作 | 说明 |
|---|---|---|
| 2026-05-09 14:23:45 | 初始化 | 创建模块级 CLAUDE.md，扫描全部 8 个源码文件 |

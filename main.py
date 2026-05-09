#!/usr/bin/env python3
"""壁纸日历 - Wallpaper Calendar Application"""

import sys
import traceback
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import QSharedMemory
from app.main_window import MainWindow
from app.database import Database
from app.scheduler import WallpaperScheduler


def exception_hook(exc_type, exc_value, exc_tb):
    """全局异常捕获，避免闪退看不到错误"""
    traceback_str = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    QMessageBox.critical(
        None, "程序错误",
        f"发生未捕获的异常：\n\n{traceback_str}"
    )
    sys.exit(1)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("壁纸日历")
    app.setApplicationVersion("1.0.0")
    app.setStyle("Fusion")

    # 安装全局异常捕获
    sys.excepthook = exception_hook

    # 单实例检查：防止同时运行多个实例导致闪退
    shared_memory = QSharedMemory("WallpaperCalendarApp")
    if not shared_memory.create(1):
        QMessageBox.warning(
            None, "壁纸日历",
            "程序已在运行中，请检查系统托盘图标。"
        )
        sys.exit(0)

    # 初始化数据库
    db = Database()
    db.initialize()

    # 创建调度器
    scheduler = WallpaperScheduler(db)

    # 创建主窗口
    window = MainWindow(db, scheduler)
    window.show()

    # 启动调度器
    scheduler.start()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

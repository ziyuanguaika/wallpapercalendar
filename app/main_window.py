"""主窗口 - 组装所有组件"""

import os
from datetime import date
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFrame, QSizePolicy, QStatusBar,
    QSystemTrayIcon, QMenu, QApplication
)
from PyQt6.QtCore import Qt, QSize, pyqtSlot
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QFont, QAction

from app.image_pool import ImagePoolPanel
from app.calendar_view import CalendarView
from app.settings_dialog import SettingsDialog
from app.database import Database
from app.scheduler import WallpaperScheduler


STYLE_SHEET = """
QMainWindow, QWidget#central {
    background: #0d1b2a;
}
QStatusBar {
    background: #0a1520;
    color: #5a8ab0;
    font-size: 11px;
    border-top: 1px solid #1a2a3a;
}
QSplitter::handle {
    background: #1a2a3a;
    width: 1px;
}
"""

NAV_BTN_STYLE = """
QPushButton {
    background: #1a3a5c;
    color: #7eb8f7;
    border: 1px solid #2a5a8c;
    border-radius: 6px;
    padding: 6px 16px;
    font-size: 13px;
    font-weight: bold;
}
QPushButton:hover { background: #1e4a7a; border-color: #4a8abf; }
QPushButton:pressed { background: #153060; }
"""

MODE_BTN_ACTIVE = """
QPushButton {
    background: #e94560;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 5px 14px;
    font-size: 12px;
    font-weight: bold;
}
"""

MODE_BTN_INACTIVE = """
QPushButton {
    background: #1a2a3a;
    color: #5a8ab0;
    border: 1px solid #2a4a6a;
    border-radius: 6px;
    padding: 5px 14px;
    font-size: 12px;
}
QPushButton:hover { background: #1e3a5a; }
"""

SETTINGS_BTN_STYLE = """
QPushButton {
    background: #1a2a3a;
    color: #8090a0;
    border: 1px solid #2a4060;
    border-radius: 6px;
    padding: 5px 12px;
    font-size: 13px;
}
QPushButton:hover { background: #1e3050; color: #c0d0e0; }
"""


class MainWindow(QMainWindow):
    def __init__(self, db: Database, scheduler: WallpaperScheduler):
        super().__init__()
        self.db = db
        self.scheduler = scheduler
        self._mode = db.get_setting("mode", "fullday")

        self.setWindowTitle("壁纸日历")
        self.setMinimumSize(1050, 700)
        self.resize(1200, 750)
        self.setStyleSheet(STYLE_SHEET)

        self._setup_ui()
        self._setup_tray()
        self._connect_signals()

    def _setup_ui(self):
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ── 左侧图片池 ──
        self.image_pool = ImagePoolPanel(self.db)
        main_layout.addWidget(self.image_pool)

        # 分隔线
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.VLine)
        sep.setStyleSheet("background: #1a2a3a;")
        sep.setFixedWidth(1)
        main_layout.addWidget(sep)

        # ── 右侧主区域 ──
        right = QWidget()
        right.setStyleSheet("background: #0d1b2a;")
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        # 顶部工具栏
        toolbar = self._build_toolbar()
        right_layout.addWidget(toolbar)

        # 日历视图
        self.calendar_view = CalendarView(self.db)
        right_layout.addWidget(self.calendar_view)

        main_layout.addWidget(right, 1)

        # 状态栏
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("就绪 — 拖拽图片到日历格子上以安排壁纸")

    def _build_toolbar(self) -> QWidget:
        bar = QFrame()
        bar.setFixedHeight(52)
        bar.setStyleSheet("background: #0a1520; border-bottom: 1px solid #1a2a3a;")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(8)

        # 月份导航
        self.btn_prev = QPushButton("◀")
        self.btn_prev.setFixedWidth(36)
        self.btn_prev.setStyleSheet(NAV_BTN_STYLE)
        layout.addWidget(self.btn_prev)

        self.lbl_month = QLabel()
        self.lbl_month.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_month.setFixedWidth(160)
        self.lbl_month.setStyleSheet("color: #c0d0e0; font-size: 16px; font-weight: bold;")
        layout.addWidget(self.lbl_month)
        self._update_month_label()

        self.btn_next = QPushButton("▶")
        self.btn_next.setFixedWidth(36)
        self.btn_next.setStyleSheet(NAV_BTN_STYLE)
        layout.addWidget(self.btn_next)

        self.btn_today = QPushButton("今天")
        self.btn_today.setStyleSheet(NAV_BTN_STYLE)
        layout.addWidget(self.btn_today)

        layout.addStretch()

        # 模式切换
        mode_label = QLabel("模式:")
        mode_label.setStyleSheet("color: #5a8ab0; font-size: 12px;")
        layout.addWidget(mode_label)

        self.btn_fullday = QPushButton("全天")
        self.btn_halfday = QPushButton("半天")
        self.btn_fullday.setCheckable(True)
        self.btn_halfday.setCheckable(True)
        layout.addWidget(self.btn_fullday)
        layout.addWidget(self.btn_halfday)
        self._update_mode_buttons()

        layout.addStretch()

        # 设置
        self.btn_settings = QPushButton("⚙ 设置")
        self.btn_settings.setStyleSheet(SETTINGS_BTN_STYLE)
        layout.addWidget(self.btn_settings)

        return bar

    def _update_month_label(self):
        cv = getattr(self, "calendar_view", None)
        if cv:
            y = cv._current_year
            m = cv._current_month
        else:
            today = date.today()
            y, m = today.year, today.month
        self.lbl_month.setText(f"{y} 年 {m:02d} 月")

    def _update_mode_buttons(self):
        if self._mode == "fullday":
            self.btn_fullday.setStyleSheet(MODE_BTN_ACTIVE)
            self.btn_halfday.setStyleSheet(MODE_BTN_INACTIVE)
        else:
            self.btn_halfday.setStyleSheet(MODE_BTN_ACTIVE)
            self.btn_fullday.setStyleSheet(MODE_BTN_INACTIVE)

    def _setup_tray(self):
        """系统托盘"""
        self.tray_icon = QSystemTrayIcon(self)

        # 创建一个简单的图标
        pixmap = QPixmap(32, 32)
        pixmap.fill(QColor("#e94560"))
        painter = QPainter(pixmap)
        painter.setPen(QColor("white"))
        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "壁")
        painter.end()
        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("壁纸日历")

        tray_menu = QMenu()
        tray_menu.setStyleSheet("""
            QMenu {
                background: #1a2a3a;
                color: #c0d0e0;
                border: 1px solid #2a4a6a;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item { padding: 6px 16px; border-radius: 4px; }
            QMenu::item:selected { background: #2a4a6a; }
        """)

        action_show = QAction("显示主窗口", self)
        action_show.triggered.connect(self.show_and_raise)
        tray_menu.addAction(action_show)

        action_force = QAction("立即检查并切换壁纸", self)
        action_force.triggered.connect(self.scheduler.force_check)
        tray_menu.addAction(action_force)

        tray_menu.addSeparator()

        action_quit = QAction("退出", self)
        action_quit.triggered.connect(QApplication.quit)
        tray_menu.addAction(action_quit)

        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self._tray_activated)
        self.tray_icon.show()

    def _tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_and_raise()

    def show_and_raise(self):
        self.show()
        self.raise_()
        self.activateWindow()

    def _connect_signals(self):
        self.btn_prev.clicked.connect(self._on_prev_month)
        self.btn_next.clicked.connect(self._on_next_month)
        self.btn_today.clicked.connect(self._on_today)
        self.btn_fullday.clicked.connect(lambda: self._set_mode("fullday"))
        self.btn_halfday.clicked.connect(lambda: self._set_mode("halfday"))
        self.btn_settings.clicked.connect(self._open_settings)

        self.image_pool.image_folder_changed.connect(self._on_folder_changed)

        self.calendar_view.schedule_changed.connect(self._on_schedule_changed)
        self.calendar_view.schedule_removed.connect(self._on_schedule_removed)

        self.scheduler.status_updated.connect(self.status_bar.showMessage)
        self.scheduler.wallpaper_changed.connect(self._on_wallpaper_changed)

    @pyqtSlot()
    def _on_prev_month(self):
        self.calendar_view.go_prev_month()
        self._update_month_label()

    @pyqtSlot()
    def _on_next_month(self):
        self.calendar_view.go_next_month()
        self._update_month_label()

    @pyqtSlot()
    def _on_today(self):
        self.calendar_view.go_today()
        self._update_month_label()

    def _set_mode(self, mode: str):
        self._mode = mode
        self.db.set_setting("mode", mode)
        self.calendar_view.set_mode(mode)
        self._update_mode_buttons()
        self.scheduler.force_check()

    def _open_settings(self):
        dlg = SettingsDialog(self.db, self)
        dlg.settings_changed.connect(self._on_settings_changed)
        dlg.exec()

    def _on_settings_changed(self, settings: dict):
        new_mode = settings.get("mode", "fullday")
        if new_mode != self._mode:
            self._mode = new_mode
            self.calendar_view.set_mode(new_mode)
            self._update_mode_buttons()
        self.scheduler.force_check()
        self.status_bar.showMessage("设置已保存")

    def _on_folder_changed(self, folder: str):
        self.status_bar.showMessage(f"图片文件夹: {folder}")

    def _on_schedule_changed(self, date_str: str, period: str, image_path: str):
        period_name = {"fullday": "全天", "morning": "上午", "afternoon": "下午"}.get(period, period)
        self.status_bar.showMessage(
            f"已安排 {date_str} {period_name} → {os.path.basename(image_path)}"
        )
        self.scheduler.force_check()

    def _on_schedule_removed(self, date_str: str, period: str):
        self.status_bar.showMessage(f"已移除 {date_str} 的安排")

    def _on_wallpaper_changed(self, image_path: str):
        self.tray_icon.setToolTip(f"壁纸日历 — 当前: {os.path.basename(image_path)}")

    def closeEvent(self, event):
        # 最小化到托盘而不是退出
        event.ignore()
        self.hide()
        self.tray_icon.showMessage(
            "壁纸日历",
            "程序已最小化到托盘，双击图标可重新打开",
            QSystemTrayIcon.MessageIcon.Information,
            2000
        )

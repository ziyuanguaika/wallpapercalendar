"""设置对话框"""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout,
    QLabel, QComboBox, QTimeEdit, QPushButton,
    QGroupBox, QRadioButton, QButtonGroup, QFrame
)
from PyQt6.QtCore import Qt, QTime, pyqtSignal
from PyQt6.QtGui import QFont


class SettingsDialog(QDialog):
    settings_changed = pyqtSignal(dict)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("⚙ 设置")
        self.setMinimumWidth(520)
        self.setModal(True)
        self._setup_ui()
        self._load_settings()
        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet("""
            QDialog {
                background: #0d1b2a;
                color: #c0d0e0;
            }
            QGroupBox {
                background: #111827;
                border: 1px solid #1e3050;
                border-radius: 8px;
                margin-top: 22px;
                padding: 12px;
                padding-top: 6px;
                color: #7eb8f7;
                font-weight: bold;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                top: -14px;
            }
            QLabel { color: #c0d0e0; }
            QRadioButton { color: #c0d0e0; }
            QRadioButton::indicator:checked { background: #e94560; border-radius: 5px; }
            QTimeEdit {
                background: #1a2a3a;
                border: 1px solid #2a4a6a;
                color: #c0d0e0;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QComboBox {
                background: #1a2a3a;
                border: 1px solid #2a4a6a;
                color: #c0d0e0;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QComboBox QAbstractItemView {
                background: #1a2a3a;
                color: #c0d0e0;
                selection-background-color: #2a4a6a;
            }
            QPushButton {
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: bold;
            }
        """)

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        # 切换模式
        group_mode = QGroupBox("📅 切换模式")
        mode_layout = QVBoxLayout(group_mode)
        self.btn_group = QButtonGroup(self)
        self.radio_fullday = QRadioButton("按日模式 — 一张图管一整天")
        self.radio_halfday = QRadioButton("按半天模式 — 上午/下午各一张")
        self.btn_group.addButton(self.radio_fullday, 0)
        self.btn_group.addButton(self.radio_halfday, 1)
        mode_layout.addWidget(self.radio_fullday)
        mode_layout.addWidget(self.radio_halfday)
        layout.addWidget(group_mode)

        # 切换时间
        group_time = QGroupBox("⏰ 切换时间设定")
        time_layout = QFormLayout(group_time)
        time_layout.setSpacing(8)

        self.time_daily = QTimeEdit()
        self.time_daily.setDisplayFormat("HH:mm")
        time_layout.addRow("按日模式切换时间:", self.time_daily)

        self.time_morning = QTimeEdit()
        self.time_morning.setDisplayFormat("HH:mm")
        time_layout.addRow("半天模式 - 上午开始:", self.time_morning)

        self.time_afternoon = QTimeEdit()
        self.time_afternoon.setDisplayFormat("HH:mm")
        time_layout.addRow("半天模式 - 下午开始:", self.time_afternoon)
        layout.addWidget(group_time)

        # 无安排兜底
        group_fallback = QGroupBox("🎲 无安排时的兜底行为")
        fb_layout = QVBoxLayout(group_fallback)
        self.combo_fallback = QComboBox()
        self.combo_fallback.addItems([
            "保持上一张壁纸不变",
            "恢复系统默认壁纸",
            "从图片池随机选一张",
        ])
        fb_layout.addWidget(self.combo_fallback)
        layout.addWidget(group_fallback)

        layout.addStretch()

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setStyleSheet("background:#1a2a3a; color:#8090a0; border:1px solid #2a4a6a;")
        self.btn_cancel.clicked.connect(self.reject)

        self.btn_save = QPushButton("保存设置")
        self.btn_save.setStyleSheet("background:#e94560; color:white; border:none;")
        self.btn_save.clicked.connect(self._save)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

    def _load_settings(self):
        s = self.db.get_all_settings()
        mode = s.get("mode", "fullday")
        if mode == "halfday":
            self.radio_halfday.setChecked(True)
        else:
            self.radio_fullday.setChecked(True)

        def parse_time(t_str, default="08:00"):
            parts = t_str.split(":") if t_str else default.split(":")
            return QTime(int(parts[0]), int(parts[1]))

        self.time_daily.setTime(parse_time(s.get("daily_switch_time", "08:00")))
        self.time_morning.setTime(parse_time(s.get("morning_time", "08:00")))
        self.time_afternoon.setTime(parse_time(s.get("afternoon_time", "14:00")))

        fb_map = {"keep": 0, "default": 1, "random": 2}
        self.combo_fallback.setCurrentIndex(fb_map.get(s.get("fallback", "keep"), 0))

    def _save(self):
        mode = "halfday" if self.radio_halfday.isChecked() else "fullday"
        self.db.set_setting("mode", mode)
        self.db.set_setting("daily_switch_time", self.time_daily.time().toString("HH:mm"))
        self.db.set_setting("morning_time", self.time_morning.time().toString("HH:mm"))
        self.db.set_setting("afternoon_time", self.time_afternoon.time().toString("HH:mm"))

        fb_list = ["keep", "default", "random"]
        self.db.set_setting("fallback", fb_list[self.combo_fallback.currentIndex()])

        self.settings_changed.emit(self.db.get_all_settings())
        self.accept()

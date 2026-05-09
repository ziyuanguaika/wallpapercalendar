"""调度器模块 - 后台定时自动切换壁纸"""

import os
import random
import logging
from datetime import datetime
from PyQt6.QtCore import QTimer, QObject, pyqtSignal

from app.database import Database
from app.wallpaper import set_wallpaper, restore_default_wallpaper

logger = logging.getLogger(__name__)


class WallpaperScheduler(QObject):
    wallpaper_changed = pyqtSignal(str)   # 发出壁纸路径信号
    status_updated = pyqtSignal(str)      # 状态信息信号

    def __init__(self, db: Database):
        super().__init__()
        self.db = db
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._check_and_switch)
        self._last_switched = None  # (date_str, period) 上次切换的状态

    def start(self):
        """启动调度器，每 30 秒检查一次"""
        self._timer.start(30_000)
        # 立即执行一次
        self._check_and_switch()
        logger.info("调度器已启动")

    def stop(self):
        self._timer.stop()

    def apply_now(self, image_path: str) -> bool:
        """立即应用指定壁纸"""
        if set_wallpaper(image_path):
            self.wallpaper_changed.emit(image_path)
            self.status_updated.emit(f"已应用: {os.path.basename(image_path)}")
            return True
        else:
            self.status_updated.emit("壁纸设置失败")
            return False

    def _check_and_switch(self):
        """检查当前时间，决定是否切换壁纸"""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        mode = self.db.get_setting("mode", "fullday")

        if mode == "fullday":
            period = "fullday"
            switch_time = self.db.get_setting("daily_switch_time", "08:00")
            current_time = now.strftime("%H:%M")
            # 只在切换时间后才应用（避免午夜00:00就切换，而是等到用户设定时间）
            if current_time < switch_time:
                # 还没到今天的切换时间，用昨天的规则
                from datetime import timedelta
                yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
                self._apply_date_period(yesterday, period)
                return
        else:
            morning_time = self.db.get_setting("morning_time", "08:00")
            afternoon_time = self.db.get_setting("afternoon_time", "14:00")
            current_time = now.strftime("%H:%M")

            if current_time >= afternoon_time:
                period = "afternoon"
            elif current_time >= morning_time:
                period = "morning"
            else:
                from datetime import timedelta
                yesterday = (now - timedelta(days=1)).strftime("%Y-%m-%d")
                self._apply_date_period(yesterday, "afternoon")
                return

        # 防止重复切换
        key = (date_str, period)
        if key == self._last_switched:
            return

        self._apply_date_period(date_str, period)

    def _apply_date_period(self, date_str: str, period: str):
        """应用指定日期时段的壁纸"""
        schedule = self.db.get_schedule(date_str)
        image_path = schedule.get(period) or schedule.get("fullday")

        if not image_path or not os.path.isfile(image_path):
            # 兜底处理
            fallback = self.db.get_setting("fallback", "keep")
            if fallback == "random":
                image_path = self._get_random_image()
            elif fallback == "default":
                restore_default_wallpaper()
                self._last_switched = (date_str, period)
                self.status_updated.emit("已恢复系统默认壁纸")
                return

        if image_path and os.path.isfile(image_path):
            if set_wallpaper(image_path):
                self._last_switched = (date_str, period)
                self.wallpaper_changed.emit(image_path)
                self.status_updated.emit(
                    f"{date_str} {period} → {os.path.basename(image_path)}"
                )
                logger.info(f"已切换壁纸: {image_path}")

    def _get_random_image(self) -> str | None:
        """从图片池中随机选一张"""
        folder = self.db.get_setting("image_folder", "")
        if not folder or not os.path.isdir(folder):
            return None
        exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}
        images = [
            os.path.join(folder, f) for f in os.listdir(folder)
            if os.path.splitext(f)[1].lower() in exts
        ]
        return random.choice(images) if images else None

    def force_check(self):
        """强制立即检查并切换"""
        self._last_switched = None
        self._check_and_switch()

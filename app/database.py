"""数据库模块 - 使用 SQLite 存储日程和配置"""

import sqlite3
import os
from datetime import date, datetime
from pathlib import Path


class Database:
    def __init__(self):
        config_dir = Path.home() / ".wallpaper_calendar"
        config_dir.mkdir(exist_ok=True)
        self.db_path = str(config_dir / "wallpaper_calendar.db")
        self._conn = None

    def _get_conn(self):
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.row_factory = sqlite3.Row
        return self._conn

    def initialize(self):
        """初始化数据库表结构"""
        conn = self._get_conn()
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS schedule (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                period TEXT NOT NULL DEFAULT 'fullday',
                image_path TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(date, period)
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_schedule_date ON schedule(date);
        """)
        conn.commit()

        # 初始化默认设置
        defaults = {
            "image_folder": "",
            "mode": "fullday",           # fullday / halfday
            "morning_time": "08:00",
            "afternoon_time": "14:00",
            "daily_switch_time": "08:00",
            "fallback": "keep",          # keep / default / random
        }
        for key, value in defaults.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)",
                (key, value)
            )
        conn.commit()

    def get_setting(self, key: str, default=None):
        conn = self._get_conn()
        row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str):
        conn = self._get_conn()
        conn.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, value)
        )
        conn.commit()

    def get_all_settings(self) -> dict:
        conn = self._get_conn()
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        return {row["key"]: row["value"] for row in rows}

    def set_schedule(self, date_str: str, period: str, image_path: str):
        """设置某天某时段的壁纸"""
        conn = self._get_conn()
        conn.execute(
            "INSERT OR REPLACE INTO schedule (date, period, image_path) VALUES (?, ?, ?)",
            (date_str, period, image_path)
        )
        conn.commit()

    def remove_schedule(self, date_str: str, period: str):
        """删除某天某时段的壁纸安排"""
        conn = self._get_conn()
        conn.execute(
            "DELETE FROM schedule WHERE date=? AND period=?",
            (date_str, period)
        )
        conn.commit()

    def get_schedule(self, date_str: str) -> dict:
        """获取某天的壁纸安排，返回 {period: image_path}"""
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT period, image_path FROM schedule WHERE date=?",
            (date_str,)
        ).fetchall()
        return {row["period"]: row["image_path"] for row in rows}

    def get_schedule_range(self, start_date: str, end_date: str) -> dict:
        """获取日期范围内的所有安排，返回 {date_str: {period: image_path}}"""
        conn = self._get_conn()
        rows = conn.execute(
            "SELECT date, period, image_path FROM schedule WHERE date BETWEEN ? AND ? ORDER BY date",
            (start_date, end_date)
        ).fetchall()
        result = {}
        for row in rows:
            d = row["date"]
            if d not in result:
                result[d] = {}
            result[d][row["period"]] = row["image_path"]
        return result

    def get_current_wallpaper(self) -> str | None:
        """根据当前时间获取应该显示的壁纸路径"""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M")
        mode = self.get_setting("mode", "fullday")

        schedule = self.get_schedule(date_str)
        if not schedule:
            return None

        if mode == "fullday":
            return schedule.get("fullday")
        else:
            # 半天模式：判断当前属于上午还是下午
            morning_time = self.get_setting("morning_time", "08:00")
            afternoon_time = self.get_setting("afternoon_time", "14:00")

            if time_str >= afternoon_time:
                path = schedule.get("afternoon") or schedule.get("morning")
            elif time_str >= morning_time:
                path = schedule.get("morning") or schedule.get("afternoon")
            else:
                # 午夜到上午开始之前，尝试用昨天的
                path = schedule.get("morning") or schedule.get("afternoon")
            return path

    def get_all_scheduled_images(self) -> set:
        """获取所有已安排的图片路径集合"""
        conn = self._get_conn()
        rows = conn.execute("SELECT DISTINCT image_path FROM schedule").fetchall()
        return {row["image_path"] for row in rows}

    def batch_set_schedule(self, dates: list, period: str, image_path: str):
        """批量设置多个日期的壁纸"""
        conn = self._get_conn()
        for date_str in dates:
            conn.execute(
                "INSERT OR REPLACE INTO schedule (date, period, image_path) VALUES (?, ?, ?)",
                (date_str, period, image_path)
            )
        conn.commit()

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

"""日历视图 - 月历主界面，支持拖拽排程"""

import os
import calendar
from datetime import date, datetime, timedelta
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QSizePolicy, QToolTip,
    QMenu, QApplication
)
from PyQt6.QtCore import (
    Qt, QDate, QSize, QRect, QPoint, QMimeData, QUrl,
    pyqtSignal, QTimer
)
from PyQt6.QtGui import (
    QPainter, QPixmap, QColor, QFont, QPen, QBrush,
    QPainterPath, QCursor
)


CELL_WIDTH = 130
CELL_HEIGHT = 100
HEADER_HEIGHT = 28
WEEKDAY_HEADER_HEIGHT = 36

COLORS = {
    "bg": QColor("#0d1b2a"),
    "cell_bg": QColor("#111827"),
    "cell_today": QColor("#1a3a5c"),
    "cell_other_month": QColor("#0a1520"),
    "cell_selected": QColor("#1e4a7a"),
    "cell_hover": QColor("#1a2e45"),
    "cell_border": QColor("#1e2d40"),
    "text_normal": QColor("#c0d0e0"),
    "text_today": QColor("#7eb8f7"),
    "text_other": QColor("#3a5a7a"),
    "weekday_header_bg": QColor("#0a1520"),
    "weekday_text": QColor("#5a8ab0"),
    "weekend_text": QColor("#8060a0"),
    "drop_highlight": QColor("#e94560"),
    "period_divider": QColor("#1e3050"),
    "nav_btn": QColor("#1a3a5c"),
}

WEEKDAY_NAMES = ["一", "二", "三", "四", "五", "六", "日"]


class CalendarCell:
    """单个日历格子数据"""
    def __init__(self, d: date, is_current_month: bool):
        self.date = d
        self.is_current_month = is_current_month
        self.images = {}   # {period: image_path}
        self.is_today = (d == date.today())
        self.rect = QRect()


class CalendarView(QWidget):
    """月历视图主部件"""
    schedule_changed = pyqtSignal(str, str, str)   # date_str, period, image_path
    schedule_removed = pyqtSignal(str, str)         # date_str, period
    date_clicked = pyqtSignal(date)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._current_year = date.today().year
        self._current_month = date.today().month
        self._cells: list[CalendarCell] = []
        self._hover_cell = None
        self._selected_cells: set = set()
        self._drop_cell = None
        self._drop_period = None
        self._mode = db.get_setting("mode", "fullday")

        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setMinimumSize(CELL_WIDTH * 7 + 20, CELL_HEIGHT * 6 + WEEKDAY_HEADER_HEIGHT + 60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._rebuild_cells()
        self._load_schedule()

    # ─── Navigation ──────────────────────────────────────────────

    def go_prev_month(self):
        if self._current_month == 1:
            self._current_month = 12
            self._current_year -= 1
        else:
            self._current_month -= 1
        self._rebuild_cells()
        self._load_schedule()
        self.update()

    def go_next_month(self):
        if self._current_month == 12:
            self._current_month = 1
            self._current_year += 1
        else:
            self._current_month += 1
        self._rebuild_cells()
        self._load_schedule()
        self.update()

    def go_today(self):
        self._current_year = date.today().year
        self._current_month = date.today().month
        self._rebuild_cells()
        self._load_schedule()
        self.update()

    def set_mode(self, mode: str):
        self._mode = mode
        self.update()

    def reload_schedule(self):
        self._load_schedule()
        self.update()

    # ─── Data ──────────────────────────────────────────────

    def _rebuild_cells(self):
        """重建当月的日历格子"""
        self._cells = []
        # 获取当月第一天是周几（0=周一）
        first_day = date(self._current_year, self._current_month, 1)
        first_weekday = first_day.weekday()  # 0=Mon

        # 从上一月开始填充
        start = first_day - timedelta(days=first_weekday)

        for i in range(42):  # 6行 x 7列
            d = start + timedelta(days=i)
            is_current = (d.month == self._current_month)
            self._cells.append(CalendarCell(d, is_current))

    def _load_schedule(self):
        """从数据库加载当前月的日程"""
        if not self._cells:
            return
        start = self._cells[0].date.strftime("%Y-%m-%d")
        end = self._cells[-1].date.strftime("%Y-%m-%d")
        schedule = self.db.get_schedule_range(start, end)

        for cell in self._cells:
            date_str = cell.date.strftime("%Y-%m-%d")
            cell.images = schedule.get(date_str, {})

    # ─── Layout calculation ──────────────────────────────────────────────

    def _get_grid_rect(self) -> QRect:
        """返回日历格子区域"""
        w = self.width()
        h = self.height()
        top = WEEKDAY_HEADER_HEIGHT
        return QRect(0, top, w, h - top)

    def _cell_rect(self, index: int) -> QRect:
        """计算第index个格子的矩形"""
        grid = self._get_grid_rect()
        col = index % 7
        row = index // 7
        cell_w = grid.width() // 7
        cell_h = (grid.height()) // 6
        x = grid.left() + col * cell_w
        y = grid.top() + row * cell_h
        return QRect(x, y, cell_w, cell_h)

    def _cell_at_pos(self, pos: QPoint):
        """返回鼠标位置对应的格子和时段"""
        for i, cell in enumerate(self._cells):
            r = self._cell_rect(i)
            if r.contains(pos):
                period = self._period_at_pos(r, pos)
                return cell, period
        return None, None

    def _period_at_pos(self, cell_rect: QRect, pos: QPoint) -> str:
        """根据鼠标在格子内的位置确定时段"""
        if self._mode == "fullday":
            return "fullday"
        # 半天模式：上半部分=上午，下半部分=下午
        mid_y = cell_rect.top() + cell_rect.height() // 2
        return "morning" if pos.y() < mid_y else "afternoon"

    # ─── Paint ──────────────────────────────────────────────

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        w = self.width()

        # 背景
        painter.fillRect(self.rect(), COLORS["bg"])

        # 星期头部
        self._draw_weekday_header(painter, w)

        # 格子
        for i, cell in enumerate(self._cells):
            r = self._cell_rect(i)
            cell.rect = r
            self._draw_cell(painter, cell, r, i)

    def _draw_weekday_header(self, painter: QPainter, w: int):
        col_w = w // 7
        painter.fillRect(QRect(0, 0, w, WEEKDAY_HEADER_HEIGHT), COLORS["weekday_header_bg"])

        font = QFont()
        font.setPointSize(10)
        font.setBold(True)
        painter.setFont(font)

        for i, name in enumerate(WEEKDAY_NAMES):
            x = i * col_w
            r = QRect(x, 0, col_w, WEEKDAY_HEADER_HEIGHT)
            color = COLORS["weekend_text"] if i >= 5 else COLORS["weekday_text"]
            painter.setPen(color)
            painter.drawText(r, Qt.AlignmentFlag.AlignCenter, f"周{name}")

    def _draw_cell(self, painter: QPainter, cell: CalendarCell, r: QRect, index: int):
        # 背景色
        if not cell.is_current_month:
            bg = COLORS["cell_other_month"]
        elif cell.is_today:
            bg = COLORS["cell_today"]
        elif cell == self._hover_cell:
            bg = COLORS["cell_hover"]
        else:
            bg = COLORS["cell_bg"]

        painter.fillRect(r, bg)

        # 边框
        painter.setPen(QPen(COLORS["cell_border"], 1))
        painter.drawRect(r.adjusted(0, 0, -1, -1))

        # 半天分隔线
        if self._mode == "halfday":
            mid_y = r.top() + r.height() // 2
            painter.setPen(QPen(COLORS["period_divider"], 1, Qt.PenStyle.DashLine))
            painter.drawLine(r.left() + 4, mid_y, r.right() - 4, mid_y)

        # 拖拽高亮
        if cell == self._drop_cell:
            if self._mode == "fullday":
                highlight_rect = r.adjusted(2, 2, -2, -2)
            else:
                half_h = r.height() // 2
                if self._drop_period == "morning":
                    highlight_rect = QRect(r.left() + 2, r.top() + 2, r.width() - 4, half_h - 2)
                else:
                    highlight_rect = QRect(r.left() + 2, r.top() + half_h + 2, r.width() - 4, half_h - 2)
            painter.setPen(QPen(COLORS["drop_highlight"], 2))
            painter.setBrush(QBrush(QColor(233, 69, 96, 40)))
            painter.drawRoundedRect(highlight_rect, 4, 4)
            painter.setBrush(Qt.BrushStyle.NoBrush)

        # 日期数字
        day_font = QFont()
        day_font.setPointSize(9)
        if cell.is_today:
            day_font.setBold(True)
        painter.setFont(day_font)

        if not cell.is_current_month:
            painter.setPen(COLORS["text_other"])
        elif cell.is_today:
            painter.setPen(COLORS["text_today"])
        else:
            is_weekend = cell.date.weekday() >= 5
            painter.setPen(COLORS["weekend_text"] if is_weekend else COLORS["text_normal"])

        day_rect = QRect(r.left() + 4, r.top() + 2, r.width() - 8, 20)
        painter.drawText(day_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                         str(cell.date.day))

        # 图片缩略图
        if self._mode == "fullday":
            img_path = cell.images.get("fullday")
            if img_path:
                self._draw_thumbnail(painter, img_path,
                                     QRect(r.left() + 2, r.top() + 22, r.width() - 4, r.height() - 24))
        else:
            # 上午
            morning_path = cell.images.get("morning")
            if morning_path:
                half_h = r.height() // 2
                self._draw_thumbnail(painter, morning_path,
                                     QRect(r.left() + 2, r.top() + 2, r.width() - 4, half_h - 4))
            # 下午
            afternoon_path = cell.images.get("afternoon")
            if afternoon_path:
                half_h = r.height() // 2
                self._draw_thumbnail(painter, afternoon_path,
                                     QRect(r.left() + 2, r.top() + half_h + 2, r.width() - 4, half_h - 4))

    def _draw_thumbnail(self, painter: QPainter, image_path: str, rect: QRect):
        """在格子内绘制图片缩略图"""
        if not os.path.isfile(image_path):
            # 文件丢失，画叉叉
            painter.setPen(QPen(QColor("#5a2a2a"), 1))
            painter.fillRect(rect, QColor("#2a1515"))
            painter.drawLine(rect.topLeft(), rect.bottomRight())
            painter.drawLine(rect.topRight(), rect.bottomLeft())
            return

        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            return

        pixmap = pixmap.scaled(
            rect.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        # 居中绘制
        x = rect.left() + (rect.width() - pixmap.width()) // 2
        y = rect.top() + (rect.height() - pixmap.height()) // 2

        # 圆角裁剪
        path = QPainterPath()
        path.addRoundedRect(float(rect.left()), float(rect.top()),
                            float(rect.width()), float(rect.height()), 4, 4)
        painter.setClipPath(path)
        painter.drawPixmap(x, y, pixmap)
        painter.setClipping(False)

    # ─── Events ──────────────────────────────────────────────

    def mouseMoveEvent(self, event):
        cell, _ = self._cell_at_pos(event.pos())
        if cell != self._hover_cell:
            self._hover_cell = cell
            self.update()

        # 工具提示
        if cell and cell.images:
            names = []
            for period, path in cell.images.items():
                label = {"fullday": "全天", "morning": "上午", "afternoon": "下午"}.get(period, period)
                names.append(f"{label}: {os.path.basename(path)}")
            QToolTip.showText(event.globalPosition().toPoint(), "\n".join(names))
        else:
            QToolTip.hideText()

    def leaveEvent(self, event):
        self._hover_cell = None
        self.update()

    def mousePressEvent(self, event):
        cell, period = self._cell_at_pos(event.pos())
        if not cell:
            return

        if event.button() == Qt.MouseButton.RightButton:
            self._show_context_menu(cell, period, event.globalPosition().toPoint())
        elif event.button() == Qt.MouseButton.LeftButton:
            self.date_clicked.emit(cell.date)

    def _show_context_menu(self, cell: CalendarCell, period: str, global_pos):
        menu = QMenu(self)
        menu.setStyleSheet("""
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

        date_str = cell.date.strftime("%Y-%m-%d")

        if self._mode == "fullday":
            if "fullday" in cell.images:
                action_apply = menu.addAction("🖥 立即应用为桌面")
                action_apply.triggered.connect(
                    lambda: self._apply_wallpaper(cell.images["fullday"])
                )
                menu.addSeparator()
                action_remove = menu.addAction("🗑 移除此安排")
                action_remove.triggered.connect(
                    lambda: self._remove_schedule(date_str, "fullday")
                )
        else:
            img = cell.images.get(period)
            period_name = "上午" if period == "morning" else "下午"
            if img:
                action_apply = menu.addAction(f"🖥 立即应用 ({period_name})")
                action_apply.triggered.connect(lambda: self._apply_wallpaper(img))
                menu.addSeparator()
                action_remove = menu.addAction(f"🗑 移除{period_name}安排")
                action_remove.triggered.connect(lambda: self._remove_schedule(date_str, period))

        if menu.actions():
            menu.exec(global_pos)

    def _apply_wallpaper(self, image_path: str):
        from app.wallpaper import set_wallpaper
        set_wallpaper(image_path)

    def _remove_schedule(self, date_str: str, period: str):
        self.db.remove_schedule(date_str, period)
        self._load_schedule()
        self.update()
        self.schedule_removed.emit(date_str, period)

    # ─── Drag & Drop ──────────────────────────────────────────────

    def dragEnterEvent(self, event):
        if event.mimeData().hasText() or event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragMoveEvent(self, event):
        cell, period = self._cell_at_pos(event.position().toPoint())
        if cell and cell.is_current_month:
            self._drop_cell = cell
            self._drop_period = period
            event.acceptProposedAction()
        else:
            self._drop_cell = None
            self._drop_period = None
            event.ignore()
        self.update()

    def dragLeaveEvent(self, event):
        self._drop_cell = None
        self._drop_period = None
        self.update()

    def dropEvent(self, event):
        cell = self._drop_cell
        period = self._drop_period
        self._drop_cell = None
        self._drop_period = None

        if not cell or not cell.is_current_month:
            event.ignore()
            self.update()
            return

        # 获取图片路径
        image_path = None
        if event.mimeData().hasText():
            image_path = event.mimeData().text()
        elif event.mimeData().hasUrls():
            url = event.mimeData().urls()[0]
            if url.isLocalFile():
                image_path = url.toLocalFile()

        if not image_path or not os.path.isfile(image_path):
            event.ignore()
            self.update()
            return

        # 检查是否为图片
        ext = os.path.splitext(image_path)[1].lower()
        valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}
        if ext not in valid_exts:
            event.ignore()
            self.update()
            return

        date_str = cell.date.strftime("%Y-%m-%d")
        self.db.set_schedule(date_str, period, image_path)
        self._load_schedule()
        self.update()
        event.acceptProposedAction()
        self.schedule_changed.emit(date_str, period, image_path)

    def sizeHint(self):
        return QSize(CELL_WIDTH * 7, CELL_HEIGHT * 6 + WEEKDAY_HEADER_HEIGHT)

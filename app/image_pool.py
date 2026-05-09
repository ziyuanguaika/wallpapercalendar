"""图片池面板 - 左侧缩略图列表，支持拖拽"""

import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QListWidget, QListWidgetItem,
    QPushButton, QLabel, QFrame, QSizePolicy, QAbstractItemView
)
from PyQt6.QtCore import Qt, QSize, QMimeData, QUrl, pyqtSignal
from PyQt6.QtGui import QPixmap, QIcon, QDrag, QPainter, QColor, QFont


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".gif"}
THUMB_SIZE = 80


class ImageListWidget(QListWidget):
    """支持拖拽的图片列表"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.DragOnly)
        self.setIconSize(QSize(THUMB_SIZE, THUMB_SIZE))
        self.setSpacing(4)
        self.setViewMode(QListWidget.ViewMode.IconMode)
        self.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.setWordWrap(True)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setStyleSheet("""
            QListWidget {
                background: #1a1a2e;
                border: none;
                padding: 4px;
            }
            QListWidget::item {
                background: #16213e;
                border-radius: 6px;
                padding: 4px;
                color: #a0a0c0;
            }
            QListWidget::item:selected {
                background: #0f3460;
                border: 2px solid #e94560;
            }
            QListWidget::item:hover {
                background: #0d2137;
            }
        """)

    def startDrag(self, supported_actions):
        item = self.currentItem()
        if not item:
            return

        image_path = item.data(Qt.ItemDataRole.UserRole)
        if not image_path:
            return

        mime = QMimeData()
        mime.setText(image_path)
        urls = [QUrl.fromLocalFile(image_path)]
        mime.setUrls(urls)

        drag = QDrag(self)
        drag.setMimeData(mime)

        # 拖拽时显示缩略图
        pixmap = item.icon().pixmap(THUMB_SIZE, THUMB_SIZE)
        if not pixmap.isNull():
            # 添加半透明效果
            result = QPixmap(pixmap.size())
            result.fill(Qt.GlobalColor.transparent)
            painter = QPainter(result)
            painter.setOpacity(0.8)
            painter.drawPixmap(0, 0, pixmap)
            painter.end()
            drag.setPixmap(result)
            drag.setHotSpot(pixmap.rect().center())

        drag.exec(Qt.DropAction.CopyAction)


class ImagePoolPanel(QWidget):
    """图片池面板"""
    image_folder_changed = pyqtSignal(str)

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self._folder = db.get_setting("image_folder", "")
        self._setup_ui()
        if self._folder:
            self.refresh_images()

    def _setup_ui(self):
        self.setFixedWidth(200)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 标题栏
        header = QFrame()
        header.setStyleSheet("background: #0d1b2a; padding: 8px;")
        header_layout = QVBoxLayout(header)
        header_layout.setContentsMargins(8, 8, 8, 8)
        header_layout.setSpacing(6)

        title = QLabel("📁 图片池")
        title.setStyleSheet("color: #e0e0ff; font-size: 14px; font-weight: bold;")
        header_layout.addWidget(title)

        btn_row = QHBoxLayout()
        self.btn_folder = QPushButton("选择文件夹")
        self.btn_folder.setStyleSheet("""
            QPushButton {
                background: #1a3a5c;
                color: #7eb8f7;
                border: 1px solid #2a4a6c;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 11px;
            }
            QPushButton:hover { background: #1e4a7a; }
        """)
        self.btn_folder.clicked.connect(self._pick_folder)
        btn_row.addWidget(self.btn_folder)

        self.btn_refresh = QPushButton("↻")
        self.btn_refresh.setFixedWidth(28)
        self.btn_refresh.setToolTip("刷新图片列表")
        self.btn_refresh.setStyleSheet("""
            QPushButton {
                background: #1a3a5c;
                color: #7eb8f7;
                border: 1px solid #2a4a6c;
                border-radius: 4px;
                font-size: 14px;
            }
            QPushButton:hover { background: #1e4a7a; }
        """)
        self.btn_refresh.clicked.connect(self.refresh_images)
        btn_row.addWidget(self.btn_refresh)
        header_layout.addLayout(btn_row)

        self.lbl_count = QLabel("未选择文件夹")
        self.lbl_count.setStyleSheet("color: #6080a0; font-size: 10px;")
        header_layout.addWidget(self.lbl_count)

        layout.addWidget(header)

        # 图片列表
        self.list_widget = ImageListWidget()
        layout.addWidget(self.list_widget)

        # 提示文字
        self.hint_label = QLabel("从左侧拖拽图片\n到日历格子上\n即可安排壁纸")
        self.hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.hint_label.setStyleSheet("""
            color: #3a5a7a;
            font-size: 11px;
            padding: 8px;
        """)
        layout.addWidget(self.hint_label)

    def _pick_folder(self):
        from PyQt6.QtWidgets import QFileDialog
        folder = QFileDialog.getExistingDirectory(
            self, "选择图片文件夹", self._folder or os.path.expanduser("~")
        )
        if folder:
            self._folder = folder
            self.db.set_setting("image_folder", folder)
            self.image_folder_changed.emit(folder)
            self.refresh_images()

    def refresh_images(self):
        """扫描文件夹并刷新图片列表"""
        self.list_widget.clear()
        folder = self._folder

        if not folder or not os.path.isdir(folder):
            self.lbl_count.setText("文件夹不存在")
            return

        images = []
        for f in sorted(os.listdir(folder)):
            ext = os.path.splitext(f)[1].lower()
            if ext in IMAGE_EXTENSIONS:
                images.append(os.path.join(folder, f))

        for img_path in images:
            self._add_image_item(img_path)

        count = len(images)
        self.lbl_count.setText(f"{count} 张图片")
        self.hint_label.setVisible(count > 0)

    def _add_image_item(self, image_path: str):
        pixmap = QPixmap(image_path)
        if pixmap.isNull():
            return

        # 缩放为缩略图
        pixmap = pixmap.scaled(
            THUMB_SIZE, THUMB_SIZE,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        icon = QIcon(pixmap)

        item = QListWidgetItem()
        item.setIcon(icon)
        item.setText(os.path.basename(image_path)[:12])
        item.setData(Qt.ItemDataRole.UserRole, image_path)
        item.setSizeHint(QSize(THUMB_SIZE + 16, THUMB_SIZE + 24))
        item.setToolTip(os.path.basename(image_path))
        self.list_widget.addItem(item)

    def get_selected_image(self) -> str | None:
        item = self.list_widget.currentItem()
        if item:
            return item.data(Qt.ItemDataRole.UserRole)
        return None

    def set_folder(self, folder: str):
        self._folder = folder
        self.refresh_images()

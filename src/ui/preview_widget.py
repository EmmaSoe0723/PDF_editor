from PySide6.QtCore import Qt, Signal, QPointF, QRectF
from PySide6.QtGui import (
    QPixmap, QPainter, QWheelEvent, QMouseEvent, QPen, QColor, QBrush,
)
from PySide6.QtWidgets import (
    QGraphicsView, QGraphicsScene, QGraphicsPixmapItem,
    QGraphicsRectItem, QGraphicsEllipseItem, QGraphicsLineItem,
    QGraphicsPathItem, QInputDialog,
)
from PySide6.QtGui import QPainterPath

from src.models.document import PDFDocument
from src.models.annotation import AnnotationData, AnnotationType


class PreviewWidget(QGraphicsView):
    """PDFページのメインプレビュー表示ウィジェット"""

    zoom_changed = Signal(float)
    annotation_created = Signal(AnnotationData)

    ZOOM_MIN = 0.1
    ZOOM_MAX = 5.0
    ZOOM_STEP = 0.1

    def __init__(self, document: PDFDocument, parent=None):
        super().__init__(parent)
        self._document = document
        self._zoom = 1.0
        self._spread_mode = False  # 見開き表示
        self._annotation_mode = "none"
        self._annotation_color = "#FF0000"
        self._stroke_width = 2.0
        self._drawing = False
        self._draw_start: QPointF | None = None
        self._draw_points: list[QPointF] = []
        self._temp_item = None

        self._scene = QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setBackgroundBrush(Qt.GlobalColor.gray)

        self._pixmap_item: QGraphicsPixmapItem | None = None
        self._pixmap_item_right: QGraphicsPixmapItem | None = None

        self._document.page_changed.connect(self._on_page_changed)
        self._document.document_changed.connect(self._on_document_changed)

    @property
    def zoom(self) -> float:
        return self._zoom

    @zoom.setter
    def zoom(self, value: float):
        value = max(self.ZOOM_MIN, min(self.ZOOM_MAX, value))
        if value != self._zoom:
            self._zoom = value
            self.zoom_changed.emit(self._zoom)
            self._refresh()

    @property
    def spread_mode(self) -> bool:
        return self._spread_mode

    @spread_mode.setter
    def spread_mode(self, value: bool):
        if value != self._spread_mode:
            self._spread_mode = value
            self._refresh()

    def zoom_in(self):
        self.zoom = self._zoom + self.ZOOM_STEP

    def zoom_out(self):
        self.zoom = self._zoom - self.ZOOM_STEP

    def zoom_fit_width(self):
        """ウィンドウ幅に合わせてズーム"""
        if not self._document.is_open:
            return
        page_w, _ = self._document.get_page_size(self._document.current_page)
        if page_w > 0:
            viewport_w = self.viewport().width() - 20
            self.zoom = viewport_w / page_w

    def zoom_fit_page(self):
        """ページ全体が見えるようにズーム"""
        if not self._document.is_open:
            return
        page_w, page_h = self._document.get_page_size(self._document.current_page)
        if page_w > 0 and page_h > 0:
            viewport_w = self.viewport().width() - 20
            viewport_h = self.viewport().height() - 20
            self.zoom = min(viewport_w / page_w, viewport_h / page_h)

    def set_annotation_mode(self, mode: str):
        self._annotation_mode = mode
        if mode == "none":
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        else:
            self.setDragMode(QGraphicsView.DragMode.NoDrag)

    def set_annotation_color(self, color: str):
        self._annotation_color = color

    def set_stroke_width(self, width: float):
        self._stroke_width = width

    def mousePressEvent(self, event: QMouseEvent):
        if self._annotation_mode == "none" or not self._document.is_open:
            super().mousePressEvent(event)
            return
        if event.button() == Qt.MouseButton.LeftButton:
            scene_pos = self.mapToScene(event.position().toPoint())
            self._drawing = True
            self._draw_start = scene_pos
            self._draw_points = [scene_pos]

            if self._annotation_mode == "text_note":
                self._handle_text_note(scene_pos)
                self._drawing = False
            elif self._annotation_mode == "text_add":
                self._handle_text_add(scene_pos)
                self._drawing = False
            event.accept()
        else:
            super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        if not self._drawing or self._annotation_mode == "none":
            super().mouseMoveEvent(event)
            return
        scene_pos = self.mapToScene(event.position().toPoint())
        self._draw_points.append(scene_pos)

        if self._temp_item:
            self._scene.removeItem(self._temp_item)
            self._temp_item = None

        pen = QPen(QColor(self._annotation_color), self._stroke_width)

        if self._annotation_mode == "freehand":
            path = QPainterPath()
            path.moveTo(self._draw_points[0])
            for p in self._draw_points[1:]:
                path.lineTo(p)
            self._temp_item = self._scene.addPath(path, pen)
        elif self._annotation_mode in ("rect", "highlight", "underline", "strikeout"):
            r = QRectF(self._draw_start, scene_pos).normalized()
            self._temp_item = self._scene.addRect(r, pen)
        elif self._annotation_mode == "circle":
            r = QRectF(self._draw_start, scene_pos).normalized()
            self._temp_item = self._scene.addEllipse(r, pen)
        elif self._annotation_mode == "arrow":
            self._temp_item = self._scene.addLine(
                self._draw_start.x(), self._draw_start.y(),
                scene_pos.x(), scene_pos.y(), pen
            )
        event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if not self._drawing or self._annotation_mode == "none":
            super().mouseReleaseEvent(event)
            return
        self._drawing = False
        scene_pos = self.mapToScene(event.position().toPoint())

        if self._temp_item:
            self._scene.removeItem(self._temp_item)
            self._temp_item = None

        if self._draw_start is None:
            return

        pdf_start = self._scene_to_pdf(self._draw_start)
        pdf_end = self._scene_to_pdf(scene_pos)
        if pdf_start is None or pdf_end is None:
            return

        mode = self._annotation_mode
        mode_map = {
            "highlight": AnnotationType.HIGHLIGHT,
            "underline": AnnotationType.UNDERLINE,
            "strikeout": AnnotationType.STRIKEOUT,
            "rect": AnnotationType.RECT,
            "circle": AnnotationType.CIRCLE,
            "arrow": AnnotationType.ARROW,
            "freehand": AnnotationType.FREEHAND,
        }
        ann_type = mode_map.get(mode)
        if ann_type is None:
            return

        x = min(pdf_start[0], pdf_end[0])
        y = min(pdf_start[1], pdf_end[1])
        w = abs(pdf_end[0] - pdf_start[0])
        h = abs(pdf_end[1] - pdf_start[1])

        ann = AnnotationData(
            ann_type=ann_type,
            page_num=self._document.current_page,
            x=x, y=y, width=w, height=h,
            color=self._annotation_color,
            stroke_width=self._stroke_width,
        )

        if ann_type == AnnotationType.ARROW:
            ann.points = [(pdf_start[0], pdf_start[1]), (pdf_end[0], pdf_end[1])]
        elif ann_type == AnnotationType.FREEHAND:
            ann.points = [
                p for pt in self._draw_points
                if (p := self._scene_to_pdf(pt)) is not None
            ]

        self.annotation_created.emit(ann)
        event.accept()

    def _scene_to_pdf(self, scene_pos: QPointF) -> tuple[float, float] | None:
        """QGraphicsScene座標をPDFページ座標に変換する"""
        if self._pixmap_item is None:
            return None
        item_pos = self._pixmap_item.mapFromScene(scene_pos)
        pdf_x = item_pos.x() / self._zoom
        pdf_y = item_pos.y() / self._zoom
        return (pdf_x, pdf_y)

    def _handle_text_note(self, scene_pos: QPointF):
        text, ok = QInputDialog.getMultiLineText(self, "テキスト注釈", "コメント:")
        if ok and text:
            pdf_pos = self._scene_to_pdf(scene_pos)
            if pdf_pos:
                ann = AnnotationData(
                    ann_type=AnnotationType.TEXT_NOTE,
                    page_num=self._document.current_page,
                    x=pdf_pos[0], y=pdf_pos[1],
                    text=text, color=self._annotation_color,
                )
                self.annotation_created.emit(ann)

    def _handle_text_add(self, scene_pos: QPointF):
        text, ok = QInputDialog.getText(self, "テキスト追加", "テキスト:")
        if ok and text:
            pdf_pos = self._scene_to_pdf(scene_pos)
            if pdf_pos:
                ann = AnnotationData(
                    ann_type=AnnotationType.TEXT_ADD,
                    page_num=self._document.current_page,
                    x=pdf_pos[0], y=pdf_pos[1],
                    text=text, color=self._annotation_color,
                    font_size=12.0,
                )
                self.annotation_created.emit(ann)

    def wheelEvent(self, event: QWheelEvent):
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.zoom_in()
            elif delta < 0:
                self.zoom_out()
            event.accept()
        else:
            super().wheelEvent(event)

    def _on_page_changed(self, page_num: int):
        self._refresh()

    def _on_document_changed(self):
        self._refresh()

    def _refresh(self):
        """現在のページを再描画する"""
        self._scene.clear()
        self._pixmap_item = None
        self._pixmap_item_right = None

        if not self._document.is_open:
            return

        page_num = self._document.current_page
        pixmap = self._document.render_page(page_num, self._zoom)
        if pixmap.isNull():
            return

        self._pixmap_item = self._scene.addPixmap(pixmap)
        self._pixmap_item.setPos(0, 0)

        if self._spread_mode:
            next_page = page_num + 1
            if next_page < self._document.page_count:
                pixmap_right = self._document.render_page(next_page, self._zoom)
                if not pixmap_right.isNull():
                    self._pixmap_item_right = self._scene.addPixmap(pixmap_right)
                    self._pixmap_item_right.setPos(pixmap.width() + 10, 0)

        self._scene.setSceneRect(self._scene.itemsBoundingRect())

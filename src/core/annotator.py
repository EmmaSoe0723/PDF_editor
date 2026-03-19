"""注釈・マークアップ機能のコアロジック"""

import fitz  # PyMuPDF

from src.models.annotation import AnnotationData, AnnotationType


def add_text_annotation(doc: fitz.Document, ann: AnnotationData):
    """テキスト注釈（ポップアップコメント）を追加する"""
    page = doc[ann.page_num]
    point = fitz.Point(ann.x, ann.y)
    text_annot = page.add_text_annot(point, ann.text)
    text_annot.set_opacity(ann.opacity)
    if ann.color:
        r, g, b = _hex_to_rgb(ann.color)
        text_annot.set_colors(stroke=(r, g, b))
    text_annot.update()


def add_highlight(doc: fitz.Document, ann: AnnotationData):
    """ハイライト注釈を追加する"""
    page = doc[ann.page_num]
    rect = fitz.Rect(ann.x, ann.y, ann.x + ann.width, ann.y + ann.height)
    highlight = page.add_highlight_annot(rect)
    if ann.color:
        r, g, b = _hex_to_rgb(ann.color)
        highlight.set_colors(stroke=(r, g, b))
    highlight.set_opacity(ann.opacity)
    highlight.update()


def add_underline(doc: fitz.Document, ann: AnnotationData):
    """下線注釈を追加する"""
    page = doc[ann.page_num]
    rect = fitz.Rect(ann.x, ann.y, ann.x + ann.width, ann.y + ann.height)
    underline = page.add_underline_annot(rect)
    if ann.color:
        r, g, b = _hex_to_rgb(ann.color)
        underline.set_colors(stroke=(r, g, b))
    underline.update()


def add_strikeout(doc: fitz.Document, ann: AnnotationData):
    """取り消し線注釈を追加する"""
    page = doc[ann.page_num]
    rect = fitz.Rect(ann.x, ann.y, ann.x + ann.width, ann.y + ann.height)
    strikeout = page.add_strikeout_annot(rect)
    if ann.color:
        r, g, b = _hex_to_rgb(ann.color)
        strikeout.set_colors(stroke=(r, g, b))
    strikeout.update()


def add_rect_annotation(doc: fitz.Document, ann: AnnotationData):
    """矩形注釈を追加する"""
    page = doc[ann.page_num]
    rect = fitz.Rect(ann.x, ann.y, ann.x + ann.width, ann.y + ann.height)
    rect_annot = page.add_rect_annot(rect)
    r, g, b = _hex_to_rgb(ann.color)
    fill = _hex_to_rgb(ann.fill_color) if ann.fill_color else None
    rect_annot.set_colors(stroke=(r, g, b), fill=fill)
    rect_annot.set_border(width=ann.stroke_width)
    rect_annot.set_opacity(ann.opacity)
    rect_annot.update()


def add_circle_annotation(doc: fitz.Document, ann: AnnotationData):
    """円/楕円注釈を追加する"""
    page = doc[ann.page_num]
    rect = fitz.Rect(ann.x, ann.y, ann.x + ann.width, ann.y + ann.height)
    circle_annot = page.add_circle_annot(rect)
    r, g, b = _hex_to_rgb(ann.color)
    fill = _hex_to_rgb(ann.fill_color) if ann.fill_color else None
    circle_annot.set_colors(stroke=(r, g, b), fill=fill)
    circle_annot.set_border(width=ann.stroke_width)
    circle_annot.set_opacity(ann.opacity)
    circle_annot.update()


def add_line_annotation(doc: fitz.Document, ann: AnnotationData):
    """矢印/線注釈を追加する"""
    page = doc[ann.page_num]
    if len(ann.points) >= 2:
        p1 = fitz.Point(ann.points[0][0], ann.points[0][1])
        p2 = fitz.Point(ann.points[1][0], ann.points[1][1])
        line_annot = page.add_line_annot(p1, p2)
        r, g, b = _hex_to_rgb(ann.color)
        line_annot.set_colors(stroke=(r, g, b))
        line_annot.set_border(width=ann.stroke_width)
        line_annot.set_opacity(ann.opacity)
        if ann.ann_type == AnnotationType.ARROW:
            line_annot.set_line_ends(fitz.PDF_ANNOT_LE_NONE, fitz.PDF_ANNOT_LE_OPEN_ARROW)
        line_annot.update()


def add_freehand_annotation(doc: fitz.Document, ann: AnnotationData):
    """フリーハンド描画注釈を追加する"""
    page = doc[ann.page_num]
    if not ann.points:
        return
    points = [fitz.Point(px, py) for px, py in ann.points]
    ink_annot = page.add_ink_annot([points])
    r, g, b = _hex_to_rgb(ann.color)
    ink_annot.set_colors(stroke=(r, g, b))
    ink_annot.set_border(width=ann.stroke_width)
    ink_annot.set_opacity(ann.opacity)
    ink_annot.update()


def add_text_to_page(doc: fitz.Document, ann: AnnotationData):
    """ページにテキストを直接追加する"""
    page = doc[ann.page_num]
    point = fitz.Point(ann.x, ann.y + ann.font_size)
    r, g, b = _hex_to_rgb(ann.color)
    page.insert_text(
        point,
        ann.text,
        fontsize=ann.font_size,
        fontname=ann.font_name,
        color=(r, g, b),
    )


def apply_annotation(doc: fitz.Document, ann: AnnotationData):
    """AnnotationDataの種類に応じて適切な注釈を追加する"""
    handlers = {
        AnnotationType.TEXT_NOTE: add_text_annotation,
        AnnotationType.HIGHLIGHT: add_highlight,
        AnnotationType.UNDERLINE: add_underline,
        AnnotationType.STRIKEOUT: add_strikeout,
        AnnotationType.RECT: add_rect_annotation,
        AnnotationType.CIRCLE: add_circle_annotation,
        AnnotationType.ARROW: add_line_annotation,
        AnnotationType.FREEHAND: add_freehand_annotation,
        AnnotationType.TEXT_ADD: add_text_to_page,
    }
    handler = handlers.get(ann.ann_type)
    if handler:
        handler(doc, ann)


def _hex_to_rgb(hex_color: str) -> tuple[float, float, float]:
    """#RRGGBB を (0~1, 0~1, 0~1) のタプルに変換する"""
    hex_color = hex_color.lstrip("#")
    r = int(hex_color[0:2], 16) / 255.0
    g = int(hex_color[2:4], 16) / 255.0
    b = int(hex_color[4:6], 16) / 255.0
    return (r, g, b)

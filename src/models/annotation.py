"""注釈データモデル — 署名・スタンプ・図形等の統一的な表現"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class AnnotationType(Enum):
    SIGNATURE = "signature"
    STAMP = "stamp"
    TEXT_NOTE = "text_note"
    HIGHLIGHT = "highlight"
    UNDERLINE = "underline"
    STRIKEOUT = "strikeout"
    RECT = "rect"
    CIRCLE = "circle"
    ARROW = "arrow"
    FREEHAND = "freehand"
    TEXT_ADD = "text_add"
    IMAGE = "image"
    WATERMARK = "watermark"


@dataclass
class AnnotationData:
    """注釈の共通データ"""

    ann_type: AnnotationType
    page_num: int
    x: float = 0.0
    y: float = 0.0
    width: float = 100.0
    height: float = 50.0
    rotation: float = 0.0
    opacity: float = 1.0
    color: str = "#FF0000"
    text: str = ""
    font_size: float = 12.0
    font_name: str = "helv"
    image_path: str = ""
    points: list[tuple[float, float]] = field(default_factory=list)
    stroke_width: float = 2.0
    fill_color: Optional[str] = None

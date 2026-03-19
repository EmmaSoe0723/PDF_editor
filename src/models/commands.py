"""Undo/Redo用のコマンドパターン実装"""

from abc import ABC, abstractmethod


class Command(ABC):
    """コマンドの基底クラス"""

    @abstractmethod
    def execute(self):
        pass

    @abstractmethod
    def undo(self):
        pass

    @property
    @abstractmethod
    def description(self) -> str:
        pass


class CommandHistory:
    """コマンド履歴の管理クラス"""

    def __init__(self):
        self._undo_stack: list[Command] = []
        self._redo_stack: list[Command] = []

    def execute(self, command: Command):
        """コマンドを実行してUndoスタックに積む"""
        command.execute()
        self._undo_stack.append(command)
        self._redo_stack.clear()

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        command = self._undo_stack.pop()
        command.undo()
        self._redo_stack.append(command)
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        command = self._redo_stack.pop()
        command.execute()
        self._undo_stack.append(command)
        return True

    @property
    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    @property
    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    @property
    def undo_description(self) -> str:
        if self._undo_stack:
            return self._undo_stack[-1].description
        return ""

    @property
    def redo_description(self) -> str:
        if self._redo_stack:
            return self._redo_stack[-1].description
        return ""

    def clear(self):
        self._undo_stack.clear()
        self._redo_stack.clear()


class DeletePageCommand(Command):
    """ページ削除コマンド"""

    def __init__(self, document, page_num: int):
        self._document = document
        self._page_num = page_num
        self._page_data: bytes | None = None

    def execute(self):
        doc = self._document.fitz_doc
        # ページデータをバックアップ
        temp = __import__("fitz").open()
        temp.insert_pdf(doc, from_page=self._page_num, to_page=self._page_num)
        self._page_data = temp.tobytes()
        temp.close()
        doc.delete_page(self._page_num)
        self._document.is_modified = True

    def undo(self):
        doc = self._document.fitz_doc
        temp = __import__("fitz").open(stream=self._page_data, filetype="pdf")
        doc.insert_pdf(temp, start_at=self._page_num)
        temp.close()
        self._document.is_modified = True

    @property
    def description(self) -> str:
        return f"ページ {self._page_num + 1} の削除"


class RotatePageCommand(Command):
    """ページ回転コマンド"""

    def __init__(self, document, page_num: int, angle: int):
        self._document = document
        self._page_num = page_num
        self._angle = angle  # 90, 180, 270

    def execute(self):
        page = self._document.fitz_doc[self._page_num]
        page.set_rotation(page.rotation + self._angle)
        self._document.is_modified = True

    def undo(self):
        page = self._document.fitz_doc[self._page_num]
        page.set_rotation(page.rotation - self._angle)
        self._document.is_modified = True

    @property
    def description(self) -> str:
        return f"ページ {self._page_num + 1} を {self._angle}° 回転"


class MovePageCommand(Command):
    """ページ移動コマンド"""

    def __init__(self, document, from_index: int, to_index: int):
        self._document = document
        self._from = from_index
        self._to = to_index

    def execute(self):
        self._document.fitz_doc.move_page(self._from, self._to)
        self._document.is_modified = True

    def undo(self):
        # 逆方向に移動
        if self._from < self._to:
            self._document.fitz_doc.move_page(self._to - 1, self._from)
        else:
            self._document.fitz_doc.move_page(self._to, self._from + 1)
        self._document.is_modified = True

    @property
    def description(self) -> str:
        return f"ページ {self._from + 1} を {self._to + 1} へ移動"


class InsertBlankPageCommand(Command):
    """空白ページ挿入コマンド"""

    def __init__(self, document, at_index: int, width: float = 595, height: float = 842):
        self._document = document
        self._at = at_index
        self._width = width
        self._height = height

    def execute(self):
        import fitz
        self._document.fitz_doc.new_page(pno=self._at, width=self._width, height=self._height)
        self._document.is_modified = True

    def undo(self):
        self._document.fitz_doc.delete_page(self._at)
        self._document.is_modified = True

    @property
    def description(self) -> str:
        return f"ページ {self._at + 1} に空白ページ挿入"

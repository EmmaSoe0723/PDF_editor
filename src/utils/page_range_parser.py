"""ページ範囲文字列パーサー

`"1,3-5,8"` のような書式を 0-indexed のページ番号リストに変換する。
"""

from __future__ import annotations


def parse_page_range(spec: str, total_pages: int) -> list[int]:
    """ページ範囲文字列を 0-indexed のソート済み・重複排除済みリストに変換する。

    受理書式:
        - 単一ページ: ``"3"``
        - 複数ページ (カンマ区切り): ``"1,3,5"``
        - ページ範囲 (ハイフン): ``"2-7"``
        - 上記の組み合わせ: ``"1,3-5,8"``
        - 空白は許容 (``" 1, 3 - 5 "``)

    Args:
        spec: ユーザー入力のページ指定文字列 (1-indexed)。
        total_pages: PDF の総ページ数 (1 以上)。

    Returns:
        0-indexed のソート済み・重複排除済みのページ番号リスト。

    Raises:
        ValueError: 不正な入力 (空、非数値トークン、範囲逆転、範囲外) の場合。
    """
    if total_pages <= 0:
        raise ValueError("PDFのページ数が不正です")

    if spec is None or not spec.strip():
        raise ValueError("ページ指定が空です")

    pages: set[int] = set()
    tokens = [t.strip() for t in spec.split(",")]

    for token in tokens:
        if not token:
            raise ValueError("ページ指定にカンマの前後が空のトークンがあります")

        if "-" in token:
            parts = [p.strip() for p in token.split("-")]
            if len(parts) != 2 or not parts[0] or not parts[1]:
                raise ValueError(f"不正なページ範囲: '{token}'")
            try:
                start = int(parts[0])
                end = int(parts[1])
            except ValueError:
                raise ValueError(f"不正なページ範囲: '{token}'")
            if start <= 0 or end <= 0:
                raise ValueError(f"ページ番号は1以上を指定してください: '{token}'")
            if start > end:
                raise ValueError(f"範囲が不正です (開始 > 終了): '{token}'")
            if start > total_pages or end > total_pages:
                raise ValueError(
                    f"範囲外のページ番号: '{token}' (1〜{total_pages})"
                )
            for p in range(start, end + 1):
                pages.add(p - 1)
        else:
            try:
                n = int(token)
            except ValueError:
                raise ValueError(f"不正なページ指定: '{token}'")
            if n <= 0:
                raise ValueError(f"ページ番号は1以上を指定してください: '{token}'")
            if n > total_pages:
                raise ValueError(
                    f"範囲外のページ番号: {n} (1〜{total_pages})"
                )
            pages.add(n - 1)

    return sorted(pages)


def format_page_list(pages: list[int]) -> str:
    """0-indexed のページリストを ``"1,3-5,8"`` 形式の文字列に圧縮する。"""
    if not pages:
        return ""
    sorted_pages = sorted(set(pages))
    ranges: list[tuple[int, int]] = []
    start = prev = sorted_pages[0]
    for p in sorted_pages[1:]:
        if p == prev + 1:
            prev = p
            continue
        ranges.append((start, prev))
        start = prev = p
    ranges.append((start, prev))

    parts: list[str] = []
    for s, e in ranges:
        if s == e:
            parts.append(str(s + 1))
        else:
            parts.append(f"{s + 1}-{e + 1}")
    return ",".join(parts)

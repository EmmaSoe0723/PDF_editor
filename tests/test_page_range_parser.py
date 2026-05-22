"""page_range_parser のユニットテスト"""

import pytest

from src.utils.page_range_parser import parse_page_range, format_page_list


class TestParsePageRange:
    def test_single_page(self):
        assert parse_page_range("3", 10) == [2]

    def test_multiple_pages(self):
        assert parse_page_range("1,3,5", 10) == [0, 2, 4]

    def test_range(self):
        assert parse_page_range("2-7", 10) == [1, 2, 3, 4, 5, 6]

    def test_combined(self):
        assert parse_page_range("1,3-5,8", 10) == [0, 2, 3, 4, 7]

    def test_whitespace_tolerated(self):
        assert parse_page_range("  1 , 3 - 5 , 8 ", 10) == [0, 2, 3, 4, 7]

    def test_duplicates_dedup_and_sort(self):
        assert parse_page_range("5,1,3,1,4-5", 10) == [0, 2, 3, 4]

    def test_single_page_range(self):
        assert parse_page_range("3-3", 10) == [2]

    def test_full_range(self):
        assert parse_page_range("1-5", 5) == [0, 1, 2, 3, 4]

    # ── 異常系 ──

    def test_empty_string_raises(self):
        with pytest.raises(ValueError, match="空"):
            parse_page_range("", 10)

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="空"):
            parse_page_range("   ", 10)

    def test_non_numeric_raises(self):
        with pytest.raises(ValueError, match="不正"):
            parse_page_range("abc", 10)

    def test_non_numeric_in_combined_raises(self):
        with pytest.raises(ValueError, match="不正"):
            parse_page_range("1,abc,3", 10)

    def test_zero_raises(self):
        with pytest.raises(ValueError, match="1以上"):
            parse_page_range("0", 10)

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            parse_page_range("-1", 10)

    def test_out_of_range_raises(self):
        with pytest.raises(ValueError, match="範囲外"):
            parse_page_range("11", 10)

    def test_range_out_of_range_raises(self):
        with pytest.raises(ValueError, match="範囲外"):
            parse_page_range("5-15", 10)

    def test_reversed_range_raises(self):
        with pytest.raises(ValueError, match="開始 > 終了|範囲が不正"):
            parse_page_range("5-3", 10)

    def test_empty_token_raises(self):
        with pytest.raises(ValueError):
            parse_page_range("1,,3", 10)

    def test_incomplete_range_raises(self):
        with pytest.raises(ValueError):
            parse_page_range("1-", 10)

    def test_zero_total_raises(self):
        with pytest.raises(ValueError):
            parse_page_range("1", 0)


class TestFormatPageList:
    def test_empty(self):
        assert format_page_list([]) == ""

    def test_single(self):
        assert format_page_list([0]) == "1"

    def test_consecutive_compress(self):
        assert format_page_list([0, 1, 2, 3]) == "1-4"

    def test_mixed(self):
        assert format_page_list([0, 2, 3, 4, 7]) == "1,3-5,8"

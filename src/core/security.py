"""セキュリティ機能のコアロジック — パスワード設定/解除・権限制御"""

import fitz  # PyMuPDF


# PyMuPDF の権限フラグ
PERM_PRINT = fitz.PDF_PERM_PRINT
PERM_COPY = fitz.PDF_PERM_COPY
PERM_MODIFY = fitz.PDF_PERM_MODIFY
PERM_ANNOTATE = fitz.PDF_PERM_ANNOTATE
PERM_ALL = PERM_PRINT | PERM_COPY | PERM_MODIFY | PERM_ANNOTATE


def set_password(
    input_path: str,
    output_path: str,
    user_password: str = "",
    owner_password: str = "",
    permissions: int = PERM_ALL,
):
    """PDFにパスワード保護を設定して保存する

    Args:
        input_path: 入力PDFファイルパス
        output_path: 出力PDFファイルパス
        user_password: ユーザーパスワード（閲覧用）
        owner_password: オーナーパスワード（権限管理用）
        permissions: 権限フラグの組み合わせ
    """
    doc = fitz.open(input_path)
    encrypt_method = fitz.PDF_ENCRYPT_AES_256
    doc.save(
        output_path,
        encryption=encrypt_method,
        user_pw=user_password,
        owner_pw=owner_password,
        permissions=permissions,
    )
    doc.close()


def remove_password(input_path: str, output_path: str, password: str):
    """パスワード付きPDFからパスワードを解除して保存する

    Args:
        input_path: 入力PDFファイルパス
        output_path: 出力PDFファイルパス
        password: 解除に必要なパスワード
    """
    doc = fitz.open(input_path)
    if doc.is_encrypted:
        if not doc.authenticate(password):
            doc.close()
            raise PermissionError("パスワードが正しくありません。")
    doc.save(output_path, encryption=fitz.PDF_ENCRYPT_NONE)
    doc.close()


def set_password_on_doc(
    doc: fitz.Document,
    output_path: str,
    user_password: str = "",
    owner_password: str = "",
    permissions: int = PERM_ALL,
):
    """開いているドキュメントにパスワードを設定して保存する"""
    encrypt_method = fitz.PDF_ENCRYPT_AES_256
    doc.save(
        output_path,
        encryption=encrypt_method,
        user_pw=user_password,
        owner_pw=owner_password,
        permissions=permissions,
    )

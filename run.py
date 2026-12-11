from PyQt5.QtWidgets import QPlainTextEdit
from PyQt5.QtMultimedia import *
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import sys
import os
import json
import importlib.util
import shutil
from pathlib import *
from list_module import *
from fill_module import *
import re
import ast
import hashlib
from collections import defaultdict, Counter
from marketplace_widget import MarketplaceWidget
from core import *
from lorem.lorem_gen import *
import markdown
import ctypes
import subprocess
import webbrowser
import tempfile
import html as html_module
try:
    import winreg
except ImportError:
    winreg = None
from pefile import *
from capstone import *
try:
    from keystone.keystone import Ks, KS_ARCH_X86, KS_MODE_32, KS_MODE_64, KS_ARCH_ARM, KS_MODE_ARM, KS_MODE_THUMB, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN, KS_ARCH_MIPS, KS_MODE_MIPS32
except :
    try:
        from keystone import Ks, KS_ARCH_X86, KS_MODE_32, KS_MODE_64, KS_ARCH_ARM, KS_MODE_ARM, KS_MODE_THUMB, KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN, KS_ARCH_MIPS, KS_MODE_MIPS32
    except ImportError:
        Ks = None
_lorem_cache = gen_lorem()  # pre-generate lúc khởi động, đảm bảo tức thì khi dùng
def _refresh_lorem_cache():
    """Regenerate lorem cache ngầm sau khi đã dùng, đảm bảo lần sau luôn tức thì."""
    global _lorem_cache
    _lorem_cache = gen_lorem()


import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

# Fix encoding for Windows console (cp1252 cannot handle Vietnamese characters)
import io
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')
else:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

def get_vncode_config_dir() -> Path:
    """Get VNCode config directory in %APPDATA%/VNCode/."""
    appdata = os.environ.get("APPDATA", "")
    if not appdata:
        appdata = str(Path.home() / "AppData" / "Roaming")
    config_dir = Path(appdata) / "VNCode"
    config_dir.mkdir(parents=True, exist_ok=True)
    return config_dir
    
def get_json_path():
    """Get path to config_VNCode.json in %APPDATA%/VNCode/."""
    return get_vncode_config_dir() / "config_VNCode.json"
    

def setup_logging():
    """Set up centralized logging to APPDATA/VNCode/logs/vncode.log"""
    log_dir = Path(os.getenv('APPDATA')) / 'VNCode' / 'logs'
    log_dir.mkdir(parents=True, exist_ok=True)
    
    log_file = log_dir / 'vncode.log'
    logger = logging.getLogger('vncode')
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    handler = RotatingFileHandler(
        str(log_file),
        maxBytes=5*1024*1024,
        backupCount=5,
        encoding='utf-8'
    )
    handler.setLevel(logging.DEBUG)
    formatter = logging.Formatter(
        '[%(asctime)s] %(levelname)s: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    
    return logger

logger = setup_logging()

SYNTAX_INFO = {
    "python": ", ".join(sorted(KEYWORDS)),
    "c": ", ".join(C_CPP_VARIBLE_SYNTAX),
    "c++": ", ".join(C_CPP_VARIBLE_SYNTAX),
}


logger.info("2025 VNCORE LAB(alias of Nguyễn Trường Lâm)")

# Danh sách trình duyệt phổ biến theo thứ tự ưu tiên
POPULAR_BROWSER_SPECS = [
    (
        "Google Chrome",
        ["chrome.exe", "google-chrome", "chromium", "chromium-browser"],
        [r"Google\Chrome\Application\chrome.exe"],
        ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
    ),
    (
        "Microsoft Edge",
        ["msedge.exe", "microsoft-edge"],
        [r"Microsoft\Edge\Application\msedge.exe"],
        ["/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"],
    ),
    (
        "Mozilla Firefox",
        ["firefox.exe", "firefox"],
        [r"Mozilla Firefox\firefox.exe"],
        ["/Applications/Firefox.app/Contents/MacOS/firefox"],
    ),
    (
        "Brave",
        ["brave.exe", "brave-browser", "brave"],
        [r"BraveSoftware\Brave-Browser\Application\brave.exe"],
        ["/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"],
    ),
    (
        "Cốc Cốc",
        ["browser.exe"],
        [r"CocCoc\Browser\Application\browser.exe"],
        ["/Applications/CocCoc.app/Contents/MacOS/CocCoc"],
    ),
    (
        "Opera",
        ["opera.exe", "launcher.exe", "opera"],
        [
            r"Opera\launcher.exe",
            r"Opera\opera.exe",
            r"Programs\Opera\opera.exe",
            r"Programs\Opera\launcher.exe",
            r"Programs\Opera GX\opera.exe",
            r"Programs\Opera GX\launcher.exe",
        ],
        ["/Applications/Opera.app/Contents/MacOS/Opera"],
    ),
    (
        "Vivaldi",
        ["vivaldi.exe", "vivaldi"],
        [r"Vivaldi\Application\vivaldi.exe"],
        ["/Applications/Vivaldi.app/Contents/MacOS/Vivaldi"],
    ),
    (
        "Safari",
        ["safari"],
        [],
        ["/Applications/Safari.app/Contents/MacOS/Safari"],
    ),
]


def _query_windows_app_path(exe_name: str):
    """Tìm đường dẫn exe của trình duyệt từ Windows Registry App Paths."""
    if winreg is None or os.name != "nt":
        return None
    subkey = rf"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, subkey) as key:
                val, _ = winreg.QueryValueEx(key, "")
                if val:
                    cleaned = str(val).strip().strip('"')
                    if os.path.isfile(cleaned):
                        return cleaned
        except OSError:
            continue
    return None


def detect_available_browsers():
    """Phát hiện các trình duyệt web đã cài đặt, ưu tiên theo độ phổ biến."""
    found = []
    seen_paths = set()

    def _add_if_valid(display_name: str, candidate: str):
        if not candidate:
            return
        abs_path = os.path.abspath(candidate)
        if not os.path.isfile(abs_path):
            return
        norm = os.path.normcase(abs_path)
        if norm not in seen_paths:
            seen_paths.add(norm)
            found.append((display_name, abs_path))

    win_roots = []
    if os.name == "nt":
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            root = os.environ.get(env_key)
            if root and os.path.isdir(root):
                win_roots.append(root)

    for display_name, exe_names, win_rel_paths, mac_paths in POPULAR_BROWSER_SPECS:
        # 1. Kiểm tra các thư mục cài đặt chuẩn trên Windows
        for root in win_roots:
            for rel in win_rel_paths:
                _add_if_valid(display_name, os.path.join(root, rel))

        # 2. Kiểm tra Windows Registry App Paths
        for exe in exe_names:
            reg_path = _query_windows_app_path(exe)
            if reg_path:
                if exe.lower() == "browser.exe" and "coccoc" not in reg_path.lower():
                    continue
                if exe.lower() == "launcher.exe" and "opera" not in reg_path.lower():
                    continue
                _add_if_valid(display_name, reg_path)

        # 3. Kiểm tra biến môi trường PATH
        for exe in exe_names:
            which_path = shutil.which(exe)
            if which_path:
                if exe.lower() == "browser.exe" and "coccoc" not in which_path.lower():
                    continue
                if exe.lower() == "launcher.exe" and "opera" not in which_path.lower():
                    continue
                _add_if_valid(display_name, which_path)

        # 4. Kiểm tra macOS /Applications
        if sys.platform == "darwin":
            for m_path in mac_paths:
                _add_if_valid(display_name, m_path)

    return found


def select_web_browser(preferred_browser: str = "auto"):
    """
    Chọn trình duyệt web để đọc/chạy HTML, CSS, JavaScript.
    Ưu tiên lựa chọn thủ công trong Settings; nếu để 'auto' hoặc đường dẫn không còn tồn tại
    thì tự động ưu tiên các trình duyệt phổ biến hiện có trên hệ thống.
    """
    choice = (preferred_browser or "auto").strip()
    available = detect_available_browsers()

    if choice and choice.lower() != "auto":
        if os.path.isfile(choice):
            abs_choice = os.path.abspath(choice)
            norm_choice = os.path.normcase(abs_choice)
            for b_name, b_path in available:
                if os.path.normcase(b_path) == norm_choice:
                    return b_name, b_path
            return os.path.basename(abs_choice), abs_choice

        for b_name, b_path in available:
            if b_name.lower() == choice.lower():
                return b_name, b_path

        which_path = shutil.which(choice)
        if which_path:
            return os.path.basename(which_path), os.path.abspath(which_path)

        logger.warning(f"Trình duyệt '{choice}' không tìm thấy, chuyển sang tự động chọn.")

    if available:
        return available[0]

    return "Default System Browser", None

def resource_path(relative_path):
    """Trả về đường dẫn tuyệt đối đến resource, hoạt động cả khi chạy script lẫn khi build exe (PyInstaller)."""
    base = getattr(sys, '_MEIPASS', Path(__file__).parent)
    return (Path(base) / relative_path).as_posix()

class RenameDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        print("2025 VNCORE LAB (VNCode authored by Nguyễn Trường Lâm)")
        self.setWindowTitle("Rename File")
        self.setFixedSize(400, 150)
        
        layout = QVBoxLayout(self)
        
        self.label = QLabel("Enter new file name:")
        layout.addWidget(self.label)
        
        self.line_edit = QLineEdit()
        layout.addWidget(self.line_edit)
        
        self.button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        layout.addWidget(self.button_box)  
    
    def get_new_name(self):
        return self.line_edit.text()

DEFAULT_MARKDOWN_HEADER = """
<style>
    body {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
        font-size: 14px;
        line-height: 1.6;
        color: #c9d1d9;
        background-color: #0d1117;
        padding: 12px 16px;
    }
    h1, h2, h3, h4, h5, h6 {
        color: #58a6ff;
        border-bottom: 1px solid #21262d;
        padding-bottom: 0.3em;
        margin-top: 20px;
        margin-bottom: 12px;
    }
    h1 { font-size: 1.8em; }
    h2 { font-size: 1.4em; }
    h3 { font-size: 1.2em; }
    code {
        background-color: #161b22;
        padding: 0.2em 0.4em;
        border-radius: 6px;
        font-family: Consolas, monospace;
        font-size: 90%;
        color: #f0883e;
    }
    pre {
        background-color: #161b22;
        padding: 14px;
        overflow: auto;
        border-radius: 6px;
        border: 1px solid #30363d;
    }
    pre code {
        background-color: transparent;
        padding: 0;
        color: #c9d1d9;
    }
    blockquote {
        border-left: 0.25em solid #388bfd;
        color: #8b949e;
        padding: 0 1em;
        margin: 0;
    }
    table {
        border-collapse: collapse;
        width: 100%;
        margin: 14px 0;
    }
    th, td {
        border: 1px solid #30363d;
        padding: 6px 13px;
    }
    th {
        background-color: #161b22;
    }
    tr:nth-child(2n) {
        background-color: #161b22;
    }
    a {
        color: #58a6ff;
        text-decoration: none;
    }
    hr {
        height: 0.25em;
        padding: 0;
        margin: 24px 0;
        background-color: #30363d;
        border: 0;
    }
    ul, ol {
        padding-left: 2em;
    }
</style>
"""

class MarkDownEditor(QSplitter):
    textChanged = pyqtSignal()
    cursorPositionChanged = pyqtSignal()

    def __init__(self, editor=None, filename: str = None, parent=None):
        super().__init__(Qt.Horizontal, parent)
        self.filename = filename
        self.section_code = editor if editor is not None else QTextEdit()
        self.section_review = QTextBrowser(self)
        self.section_review.setOpenExternalLinks(True)
        self.section_review.setStyleSheet("""
            QTextBrowser {
                background-color: #0d1117;
                color: #c9d1d9;
                border: none;
                padding: 12px;
                selection-background-color: #264f78;
            }
        """)

        # Add code editor (left) and preview (right) directly to QSplitter
        self.addWidget(self.section_code)
        self.addWidget(self.section_review)
        self.setSizes([500, 500])
        self.setStyleSheet("""
            QSplitter::handle {
                background-color: #2b2b2b;
                width: 3px;
            }
            QSplitter::handle:hover {
                background-color: #007acc;
            }
        """)

        # Scroll synchronization (proportional with loop guard)
        self._syncing_scroll = False
        self.section_code.verticalScrollBar().valueChanged.connect(self._sync_scroll_code_to_review)
        self.section_review.verticalScrollBar().valueChanged.connect(self._sync_scroll_review_to_code)

        # Connect textChanged and cursorPositionChanged from inner editor
        self.section_code.textChanged.connect(self._on_code_text_changed)
        if hasattr(self.section_code, 'cursorPositionChanged'):
            self.section_code.cursorPositionChanged.connect(self.cursorPositionChanged.emit)

        # Debounced markdown render timer
        self.t1 = QTimer(self)
        self.t1.setSingleShot(True)
        self.t1.setInterval(250)
        self.t1.timeout.connect(self.update_markdown)

        # If filename was provided and editor is empty, load content
        if self.filename and os.path.exists(self.filename) and not self.section_code.toPlainText():
            try:
                with open(self.filename, "r", encoding='utf-8') as f:
                    self.section_code.setPlainText(f.read())
            except Exception as e:
                logger.error(f"Error loading markdown file {self.filename}: {e}")

        # Initial render
        self.update_markdown()

    def _sync_scroll_code_to_review(self):
        if self._syncing_scroll:
            return
        self._syncing_scroll = True
        try:
            sb_code = self.section_code.verticalScrollBar()
            sb_rev = self.section_review.verticalScrollBar()
            if sb_code.maximum() > 0:
                ratio = sb_code.value() / sb_code.maximum()
                sb_rev.setValue(int(ratio * sb_rev.maximum()))
        finally:
            self._syncing_scroll = False

    def _sync_scroll_review_to_code(self):
        if self._syncing_scroll:
            return
        self._syncing_scroll = True
        try:
            sb_code = self.section_code.verticalScrollBar()
            sb_rev = self.section_review.verticalScrollBar()
            if sb_rev.maximum() > 0:
                ratio = sb_rev.value() / sb_rev.maximum()
                sb_code.setValue(int(ratio * sb_code.maximum()))
        finally:
            self._syncing_scroll = False

    def _on_code_text_changed(self):
        self.t1.start()
        self.textChanged.emit()

    def update_markdown(self) -> None:
        """Render markdown to HTML preview"""
        text = self.section_code.toPlainText()
        try:
            p = markdown.markdown(text, extensions=['tables', 'fenced_code', 'nl2br', 'sane_lists'])
        except Exception as e:
            self.t1.stop()
            self.section_review.setHtml(f"<h3 style='color: #f85149; font-family: sans-serif;'>Lỗi parsing Markdown</h3><p style='color: #8b949e;'>{e}</p>")
            return

        header = DEFAULT_MARKDOWN_HEADER
        try:
            p_json = get_json_path()
            if p_json.exists():
                with open(p_json, "r", encoding='utf-8') as f:
                    cfg = json.load(f)
                    custom_header = cfg.get("header_markdown")
                    if custom_header and custom_header.strip():
                        header = custom_header
        except Exception:
            pass

        html_text = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
{header}
</head>
<body>
{p}
</body>
</html>"""
        self.section_review.setHtml(html_text)

    # Delegated methods so MarkDownEditor behaves as an editor widget
    def toPlainText(self) -> str:
        return self.section_code.toPlainText()

    def setPlainText(self, text: str) -> None:
        self.section_code.setPlainText(text)
        self.update_markdown()

    def textCursor(self) -> QTextCursor:
        return self.section_code.textCursor()

    def setTextCursor(self, cursor: QTextCursor) -> None:
        self.section_code.setTextCursor(cursor)

    def selectAll(self) -> None:
        self.section_code.selectAll()

    def document(self) -> QTextDocument:
        return self.section_code.document()

    def setFocus(self) -> None:
        self.section_code.setFocus()

    def ensureCursorVisible(self) -> None:
        if hasattr(self.section_code, 'ensureCursorVisible'):
            self.section_code.ensureCursorVisible()

    def copy(self) -> None:
        self.section_code.copy()

    def cut(self) -> None:
        self.section_code.cut()

    def paste(self) -> None:
        self.section_code.paste()

    def undo(self) -> None:
        if hasattr(self.section_code, 'undo'):
            self.section_code.undo()

    def redo(self) -> None:
        if hasattr(self.section_code, 'redo'):
            self.section_code.redo()

    def setProperty(self, name, value):
        super().setProperty(name, value)
        if hasattr(self, 'section_code') and self.section_code is not None:
            self.section_code.setProperty(name, value)

# ==============================================================================
# NON-CODE EDITOR EXCEPTIONS & ARCHITECTURE
# ==============================================================================

class NonCodeEditorError(Exception):
    """Ngoại lệ cơ sở cho các editor không phải code (Non-code editors)."""
    pass

class UnsupportedEditorError(NonCodeEditorError):
    """Ngoại lệ khi định dạng file chưa có editor hỗ trợ."""
    pass

class EditorInitializationError(NonCodeEditorError):
    """Ngoại lệ khi khởi tạo editor thất bại (file hỏng, lỗi render, v.v.)."""
    pass


class ImageViewer(QGraphicsView):
    """QGraphicsView hỗ trợ xem ảnh, kéo rê (Pan) và phóng to/thu nhỏ (Zoom) bằng con lăn chuột."""
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setAlignment(Qt.AlignCenter)
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setStyleSheet("background-color: #181818; border: none;")

    def wheelEvent(self, event):
        zoom_factor = 1.15
        if event.angleDelta().y() > 0:
            self.scale(zoom_factor, zoom_factor)
        else:
            self.scale(1.0 / zoom_factor, 1.0 / zoom_factor)

class AsmCodeEditor(QPlainTextEdit):
    """Trình soạn thảo ASM hỗ trợ phát hiện khi người dùng kết thúc dòng (Enter) để kích hoạt cập nhật Hex."""
    def __init__(self, on_line_finished=None, parent=None):
        super().__init__(parent)
        self.on_line_finished = on_line_finished

    def keyPressEvent(self, event):
        super().keyPressEvent(event)
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):
            if self.on_line_finished:
                self.on_line_finished()


class B2_ASM_C_CPP(QWidget):
    """
    Trình xem và sửa đổi mã nhị phân dạng Hex & ASM cho VNCode.
    Hỗ trợ:
    1. Cột đọc mã Hex có Offset (00000000) và Cột ASCII (Decoded text).
    2. Cột dịch ngược (Disassembly) sang mã ASM và cho phép code/chỉnh sửa trực tiếp.
    3. Khi sửa/gõ xong dòng ASM -> Tự động assemble sang mã máy -> Cập nhật cột Hex/ASCII.
    4. Tự động lưu vào file nhị phân nếu Auto-Save bật, hoặc lưu thủ công khi Save thông thường (Ctrl+S).
    5. Sao lưu an toàn (.blk) và hỗ trợ Recovery khôi phục nguyên trạng từ file .blk cùng tên.
    """
    def __init__(self, *args, **kwargs):
        parent = kwargs.pop("parent", None)
        path = kwargs.pop("path", "")
        if args:
            if isinstance(args[0], QWidget) or args[0] is None:
                parent = args[0]
                if len(args) > 1:
                    path = args[1]
            else:
                path = str(args[0])
                if len(args) > 1 and (isinstance(args[1], QWidget) or args[1] is None):
                    parent = args[1]
        super().__init__(parent)
        self.path = path or ""
        self.ext = os.path.splitext(self.path)[1].lower() if self.path else ""
        self.is_binary = True
        self.is_code_editor = False
        self.raw_data = b""
        self.max_bytes = 2 * 1024 * 1024  # Giới hạn 2MB đọc hex tức thì
        self.is_dirty = False
        self._is_updating = False

        if self.path:
            self.setProperty("file_path", os.path.abspath(self.path))
            self.file_info = QFileInfo(self.path)
        else:
            self.file_info = None

        # Timer debounce cho việc gõ ASM
        self.asm_debounce_timer = QTimer(self)
        self.asm_debounce_timer.setSingleShot(True)
        self.asm_debounce_timer.setInterval(400)
        self.asm_debounce_timer.timeout.connect(self._on_asm_line_finished)

        self._init_ui()
        if self.path and os.path.exists(self.path):
            self.load_hex_data()
            self.write_safe()
            self.load_disassembly()

    def _init_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(8, 8, 8, 8)
        self.main_layout.setSpacing(6)

        # Thanh header thông tin file và công cụ nhanh
        self.header_layout = QHBoxLayout()
        icon_unknow_path = resource_path("icon/icon_L/icon_languese_unknow.png")
        if os.path.exists(icon_unknow_path):
            self.lbl_file_icon = QLabel()
            pix = QPixmap(icon_unknow_path).scaled(18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.lbl_file_icon.setPixmap(pix)
            self.header_layout.addWidget(self.lbl_file_icon)
        title_text = self.file_info.fileName() if self.file_info else "Chưa mở file"
        self.lbl_info = QLabel(f"<b>File:</b> {title_text}")
        self.lbl_info.setStyleSheet("color: #9cdcfe; font-size: 12px;")
        self.header_layout.addWidget(self.lbl_info)
        self.header_layout.addStretch()

        self.btn_quick_recovery = QPushButton("🔄 Khôi phục gốc (.blk)")
        self.btn_quick_recovery.setStyleSheet("""
            QPushButton {
                background-color: #2d2d2d;
                color: #cccccc;
                border: 1px solid #3c3c3c;
                border-radius: 4px;
                padding: 3px 10px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0e639c;
                color: #ffffff;
            }
        """)
        self.btn_quick_recovery.clicked.connect(self.recovery_from_blk)
        self.header_layout.addWidget(self.btn_quick_recovery)

        self.main_layout.addLayout(self.header_layout)

        # Cấu hình font Monospace cho cả 3 cột để căn thẳng hàng tuyệt đối
        font_mono = QFont("Consolas", 10)
        font_mono.setStyleHint(QFont.Monospace)

        # 1. CỘT ĐỌC MÃ HEX CÓ OFFSET
        self.panel_hex = QWidget()
        layout_hex_col = QVBoxLayout(self.panel_hex)
        layout_hex_col.setContentsMargins(0, 0, 0, 0)
        layout_hex_col.setSpacing(3)
        self.lbl_hex_header = QLabel("Offset (h)   00 01 02 03 04 05 06 07  08 09 0A 0B 0C 0D 0E 0F")
        self.lbl_hex_header.setFont(font_mono)
        self.lbl_hex_header.setStyleSheet("""
            color: #569cd6;
            font-weight: bold;
            background-color: #252526;
            padding: 4px 6px;
            border: 1px solid #333333;
            border-radius: 3px;
        """)
        layout_hex_col.addWidget(self.lbl_hex_header)

        self.text_hex_original = QPlainTextEdit()
        self.text_hex_original.setReadOnly(True)
        self.text_hex_original.setFont(font_mono)
        self.text_hex_original.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.text_hex_original.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #dcdcdc;
                border: 1px solid #333333;
                border-radius: 4px;
                padding: 4px;
                selection-background-color: #264f78;
            }
        """)
        layout_hex_col.addWidget(self.text_hex_original)

        # 2. CỘT ASCII
        self.panel_ascii = QWidget()
        layout_ascii_col = QVBoxLayout(self.panel_ascii)
        layout_ascii_col.setContentsMargins(0, 0, 0, 0)
        layout_ascii_col.setSpacing(3)
        self.lbl_ascii_header = QLabel("Decoded text (ASCII)")
        self.lbl_ascii_header.setFont(font_mono)
        self.lbl_ascii_header.setStyleSheet("""
            color: #569cd6;
            font-weight: bold;
            background-color: #252526;
            padding: 4px 6px;
            border: 1px solid #333333;
            border-radius: 3px;
        """)
        layout_ascii_col.addWidget(self.lbl_ascii_header)

        self.text_hex_ascii = QPlainTextEdit()
        self.text_hex_ascii.setReadOnly(True)
        self.text_hex_ascii.setFont(font_mono)
        self.text_hex_ascii.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.text_hex_ascii.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #4ec9b0;
                border: 1px solid #333333;
                border-radius: 4px;
                padding: 4px;
                selection-background-color: #264f78;
            }
        """)
        layout_ascii_col.addWidget(self.text_hex_ascii)

        # Đồng bộ thanh cuộn giữa cột Hex và cột ASCII
        self.text_hex_original.verticalScrollBar().valueChanged.connect(self.text_hex_ascii.verticalScrollBar().setValue)
        self.text_hex_ascii.verticalScrollBar().valueChanged.connect(self.text_hex_original.verticalScrollBar().setValue)

        # 3. CỘT ASM DISASSEMBLY & EDITOR
        self.panel_asm = QWidget()
        layout_asm_col = QVBoxLayout(self.panel_asm)
        layout_asm_col.setContentsMargins(0, 0, 0, 0)
        layout_asm_col.setSpacing(3)

        asm_header_row = QHBoxLayout()
        self.lbl_asm_header = QLabel("Mã hợp ngữ (ASM) - Chỉnh sửa")
        self.lbl_asm_header.setFont(font_mono)
        self.lbl_asm_header.setStyleSheet("""
            color: #dcdcaa;
            font-weight: bold;
            background-color: #252526;
            padding: 4px 6px;
            border: 1px solid #333333;
            border-radius: 3px;
        """)
        asm_header_row.addWidget(self.lbl_asm_header, 1)

        self.combo_arch = QComboBox()
        self.combo_arch.addItems([
            "x86_64 / AMD64 (64-bit)",
            "x86 (32-bit)",
            "ARM (32-bit)",
            "ARM64 / AArch64",
            "MIPS (32-bit)"
        ])
        # Đặt kiến trúc mặc định theo hệ thống
        proc_arch = str(os.getenv("PROCESSOR_ARCHITECTURE", "")).lower()
        if "arm64" in proc_arch:
            self.combo_arch.setCurrentIndex(3)
        elif "arm" in proc_arch:
            self.combo_arch.setCurrentIndex(2)
        elif "x86" in proc_arch and "64" not in proc_arch and proc_arch != "amd64":
            self.combo_arch.setCurrentIndex(1)
        else:
            self.combo_arch.setCurrentIndex(0)

        self.combo_arch.setStyleSheet("""
            QComboBox {
                background-color: #252526;
                color: #cccccc;
                border: 1px solid #333333;
                border-radius: 3px;
                padding: 2px 6px;
                font-size: 11px;
            }
        """)
        self.combo_arch.currentIndexChanged.connect(lambda: self.load_disassembly())
        asm_header_row.addWidget(self.combo_arch)

        self.btn_redisasm = QPushButton("🔄 Dịch lại")
        self.btn_redisasm.setToolTip("Dịch ngược lại mã máy hiện tại thành ASM")
        self.btn_redisasm.setStyleSheet("""
            QPushButton {
                background-color: #252526;
                color: #cccccc;
                border: 1px solid #333333;
                border-radius: 3px;
                padding: 2px 8px;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #0e639c;
                color: #ffffff;
            }
        """)
        self.btn_redisasm.clicked.connect(self.load_disassembly)
        asm_header_row.addWidget(self.btn_redisasm)

        layout_asm_col.addLayout(asm_header_row)

        self.section_code_dicompiled = AsmCodeEditor(on_line_finished=self._on_asm_line_finished)
        self.section_code_dicompiled.setFont(font_mono)
        self.section_code_dicompiled.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.section_code_dicompiled.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #9cdcfe;
                border: 1px solid #333333;
                border-radius: 4px;
                padding: 4px;
                selection-background-color: #264f78;
            }
        """)
        self.section_code_dicompiled.textChanged.connect(self._on_asm_text_changed)
        layout_asm_col.addWidget(self.section_code_dicompiled, 1)

        self.lbl_asm_status = QLabel("Nhập lệnh ASM và nhấn Enter để tự động cập nhật Hex.")
        self.lbl_asm_status.setStyleSheet("color: #858585; font-size: 11px;")
        layout_asm_col.addWidget(self.lbl_asm_status)

        # Splitter cho phép người dùng kéo giãn linh hoạt tỷ lệ 3 cột
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.addWidget(self.panel_hex)
        self.splitter.addWidget(self.panel_ascii)
        self.splitter.addWidget(self.panel_asm)
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setStretchFactor(2, 3)

        self.layout_hex_original = QHBoxLayout()
        self.layout_hex_original.setContentsMargins(0, 0, 0, 0)
        self.layout_hex_original.addWidget(self.splitter)
        self.main_layout.addLayout(self.layout_hex_original, 1)

    def check_and_create_folder_blank(self) -> str:
        folder_dir = os.path.join(str(get_vncode_config_dir()), "blank")
        if not (os.path.isdir(folder_dir) or os.path.exists(folder_dir)):
            os.makedirs(folder_dir, exist_ok=True)
        return folder_dir

    def get_capstone_arch(self, arch_name: str):
        mapping = {
            "x86_64 / AMD64 (64-bit)": (CS_ARCH_X86, CS_MODE_64),
            "x86 (32-bit)": (CS_ARCH_X86, CS_MODE_32),
            "ARM (32-bit)": (CS_ARCH_ARM, CS_MODE_ARM),
            "ARM64 / AArch64": (CS_ARCH_ARM64, CS_MODE_ARM),
            "MIPS (32-bit)": (CS_ARCH_MIPS, CS_MODE_MIPS32),
        }
        return mapping.get(arch_name, (CS_ARCH_X86, CS_MODE_64))

    def get_keystone_arch(self, arch_name: str):
        if Ks is None:
            return None, None
        mapping = {
            "x86_64 / AMD64 (64-bit)": (KS_ARCH_X86, KS_MODE_64),
            "x86 (32-bit)": (KS_ARCH_X86, KS_MODE_32),
            "ARM (32-bit)": (KS_ARCH_ARM, KS_MODE_ARM),
            "ARM64 / AArch64": (KS_ARCH_ARM64, KS_MODE_LITTLE_ENDIAN),
            "MIPS (32-bit)": (KS_ARCH_MIPS, KS_MODE_MIPS32),
        }
        return mapping.get(arch_name, (KS_ARCH_X86, KS_MODE_64))

    def load_disassembly(self):
        """Dịch ngược mã máy nhị phân sang mã ASM (Capstone)"""
        if not self.raw_data:
            self._is_updating = True
            try:
                self.section_code_dicompiled.setPlainText("")
            finally:
                self._is_updating = False
            return

        arch_name = self.combo_arch.currentText()
        cs_arch, cs_mode = self.get_capstone_arch(arch_name)
        try:
            cs = Cs(cs_arch, cs_mode)
            cs.detail = False

            limit = min(len(self.raw_data), 64 * 1024)
            data = self.raw_data[:limit]

            asm_lines = []
            offset = 0
            base_addr = 0x1000

            while offset < len(data):
                disasm_gen = cs.disasm(data[offset:], base_addr + offset, count=1)
                insn = next(disasm_gen, None)
                if insn:
                    asm_lines.append(f"{insn.mnemonic} {insn.op_str}".strip())
                    offset += insn.size
                else:
                    asm_lines.append(f".byte 0x{data[offset]:02x}")
                    offset += 1

            self._is_updating = True
            try:
                self.section_code_dicompiled.setPlainText("\n".join(asm_lines))
            finally:
                self._is_updating = False

            trunc_note = f" (giới hạn {limit:,} bytes đầu)" if limit < len(self.raw_data) else ""
            self.lbl_asm_status.setText(f"Đã dịch {len(asm_lines):,} dòng lệnh ASM{trunc_note}")
            self.lbl_asm_status.setStyleSheet("color: #858585; font-size: 11px;")
        except Exception as e:
            logger.error(f"Lỗi disassembly: {e}")
            self.lbl_asm_status.setText(f"Lỗi disassembly: {e}")
            self.lbl_asm_status.setStyleSheet("color: #f14c4c; font-size: 11px;")

    def _on_asm_text_changed(self):
        if not self._is_updating:
            self.asm_debounce_timer.start()

    @staticmethod
    def preprocess_asm(code: str) -> str:
        """Hỗ trợ cả db/DB (Intel) lẫn .byte (GNU) cho Keystone"""
        lines = []
        for line in code.splitlines():
            trimmed = line.strip()
            if not trimmed or trimmed.startswith(";") or trimmed.startswith("//"):
                continue
            m = re.match(r'^(?:db|DB)\s+(.+)$', trimmed)
            if m:
                lines.append(f".byte {m.group(1)}")
            else:
                lines.append(trimmed)
        return "\n".join(lines)

    def _on_asm_line_finished(self):
        """Khi code xong 1 dòng ASM: dịch ASM -> mã máy -> cập nhật cột Hex & ASCII -> lưu vào binary nếu bật auto save."""
        if self._is_updating:
            return

        asm_code = self.section_code_dicompiled.toPlainText().strip()
        if not asm_code:
            return

        if Ks is None:
            self.lbl_asm_status.setText("⚠️ Thư viện keystone-engine chưa được cài đặt")
            self.lbl_asm_status.setStyleSheet("color: #f14c4c; font-size: 11px;")
            return

        arch_name = self.combo_arch.currentText()
        ks_arch, ks_mode = self.get_keystone_arch(arch_name)
        if not ks_arch:
            self.lbl_asm_status.setText(f"⚠️ Chưa hỗ trợ assemble kiến trúc '{arch_name}'")
            self.lbl_asm_status.setStyleSheet("color: #ce9178; font-size: 11px;")
            return

        try:
            ks = Ks(ks_arch, ks_mode)
            clean_asm = self.preprocess_asm(asm_code)
            encoding, count = ks.asm(clean_asm)
            if encoding:
                new_bytes = bytes(encoding)
                self.raw_data = new_bytes
                self._update_hex_and_ascii_views()

                if self.is_auto_save_active():
                    self.save_binary_file()
                    self.lbl_asm_status.setText(f"✅ Đã biên dịch {count} lệnh & Tự động lưu ({len(new_bytes):,} bytes)")
                    self.lbl_asm_status.setStyleSheet("color: #4ec9b0; font-size: 11px;")
                else:
                    self.is_dirty = True
                    self.lbl_asm_status.setText(f"✅ Đã cập nhật Hex ({len(new_bytes):,} bytes - Nhấn Ctrl+S để lưu)")
                    self.lbl_asm_status.setStyleSheet("color: #dcdcaa; font-size: 11px;")
        except Exception as e:
            self.lbl_asm_status.setText(f"⚠️ Lỗi cú pháp ASM: {e}(có thể bỏ qua nếu code chưa xong)")
            self.lbl_asm_status.setStyleSheet("color: #f14c4c; font-size: 11px;")

    def is_auto_save_active(self) -> bool:
        """Kiểm tra xem chế độ Auto Save của ứng dụng có đang bật không"""
        win = self.window()
        if hasattr(win, "auto_save_enabled"):
            return getattr(win, "auto_save_enabled", False)
        try:
            path_json = get_json_path()
            if path_json.exists():
                with open(path_json, "r", encoding="utf-8") as f:
                    return json.load(f).get("auto_save", False)
        except Exception:
            pass
        return False

    def save_binary_file(self):
        """Lưu dữ liệu nhị phân thô hiện tại vào file trên ổ đĩa"""
        if not self.path:
            return
        try:
            with open(self.path, "wb") as f:
                f.write(self.raw_data)
            self.is_dirty = False
            if hasattr(self, "file_info") and self.file_info:
                self.file_info.refresh()
                sz = len(self.raw_data)
                ext_name = self.ext.upper() if self.ext else "BINARY"
                self.lbl_info.setText(f"🖹 <b>File:</b> {self.file_info.fileName()} | <b>Kích thước:</b> {sz:,} bytes | <b>Định dạng:</b> {ext_name}")
            logger.info(f"Đã lưu file nhị phân thành công: {self.path}")
        except Exception as e:
            logger.error(f"Lỗi khi lưu file nhị phân '{self.path}': {e}")
            QMessageBox.critical(self, "Lỗi lưu file", f"Không thể lưu file nhị phân: {e}")

    def recovery_from_blk(self, silent: bool = False) -> bool:
        """Khôi phục lại file nhị phân theo nội dung trong file .blk cùng tên đã lưu trong blank/"""
        folder_dir = self.check_and_create_folder_blank()
        file_name = os.path.basename(self.path)
        self.file_path_safe = os.path.join(folder_dir, f"{file_name}.blk")

        if not os.path.exists(self.file_path_safe):
            if not silent:
                QMessageBox.warning(
                    self, "Không tìm thấy bản lưu phục hồi",
                    f"Không tìm thấy file sao lưu phục hồi (.blk) cho file này tại:\n{self.file_path_safe}"
                )
            return False

        try:
            with open(self.file_path_safe, "rb") as f:
                backup_data = f.read()

            self.raw_data = backup_data
            # Ghi đè lại nội dung vào file binary chính
            with open(self.path, "wb") as f:
                f.write(self.raw_data)

            # Cập nhật lại Hex, ASCII và nạp lại ASM
            self._update_hex_and_ascii_views()
            self.load_disassembly()
            self.is_dirty = False

            self.lbl_asm_status.setText(f"🔄 Đã khôi phục hoàn toàn từ {file_name}.blk ({len(backup_data):,} bytes)")
            self.lbl_asm_status.setStyleSheet("color: #4ec9b0; font-size: 11px;")

            if not silent:
                QMessageBox.information(
                    self, "Khôi phục thành công",
                    f"Đã khôi phục dữ liệu nhị phân thành công từ file backup:\n{self.file_path_safe}"
                )
            return True
        except Exception as e:
            logger.error(f"Lỗi khôi phục từ '{self.file_path_safe}': {e}")
            if not silent:
                QMessageBox.critical(self, "Lỗi khôi phục", f"Không thể khôi phục file: {e}")
            return False

    def get_hex_text(self):
        if not self.path or not os.path.exists(self.path):
            return "", ""
        try:
            with open(self.path, "rb") as f:
                self.raw_data = f.read(self.max_bytes)
        except Exception as e:
            logger.error(f"Lỗi đọc file nhị phân '{self.path}': {e}")
            return "", ""

        return self._format_hex_and_ascii(self.raw_data)

    def _format_hex_and_ascii(self, data: bytes):
        hex_lines = []
        ascii_lines = []
        chunk_size = 16

        for offset in range(0, len(data), chunk_size):
            chunk = data[offset:offset + chunk_size]
            offset_str = f"{offset:08X}"
            hex_part1 = " ".join(f"{b:02X}" for b in chunk[:8])
            hex_part2 = " ".join(f"{b:02X}" for b in chunk[8:])
            hex_bytes_str = f"{hex_part1}  {hex_part2}" if hex_part2 else hex_part1
            hex_lines.append(f"{offset_str}  {hex_bytes_str:<48}")
            ascii_str = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
            ascii_lines.append(ascii_str)

        return "\n".join(hex_lines), "\n".join(ascii_lines)

    def _update_hex_and_ascii_views(self):
        """Cập nhật hiển thị cột Hex và cột ASCII từ self.raw_data"""
        hex_text, ascii_text = self._format_hex_and_ascii(self.raw_data)
        self.text_hex_original.setPlainText(hex_text)
        self.text_hex_ascii.setPlainText(ascii_text)
        if self.file_info:
            sz = len(self.raw_data)
            ext_name = self.ext.upper() if self.ext else "BINARY"
            self.lbl_info.setText(f"🖹 <b>File:</b> {self.file_info.fileName()} | <b>Kích thước:</b> {sz:,} bytes | <b>Định dạng:</b> {ext_name}")

    def load_hex_data(self):
        hex_text, ascii_text = self.get_hex_text()
        self.text_hex_original.setPlainText(hex_text)
        self.text_hex_ascii.setPlainText(ascii_text)
        if self.file_info:
            sz = self.file_info.size()
            ext_name = self.ext.upper() if self.ext else "BINARY"
            self.lbl_info.setText(f"🖹 <b>File:</b> {self.file_info.fileName()} | <b>Kích thước:</b> {sz:,} bytes | <b>Định dạng:</b> {ext_name}")

    def write_safe(self):
        """Tạo bản sao lưu ban đầu nguyên vẹn vào blank/<file_name>.blk để phục vụ Recovery"""
        if not self.path or not os.path.exists(self.path):
            return
        try:
            folder_dir = self.check_and_create_folder_blank()
            file_name = os.path.basename(self.path)
            self.file_path_safe = os.path.join(folder_dir, f"{file_name}.blk")
            # Chỉ ghi bản sao lưu nếu chưa tồn tại, giữ nguyên trạng file gốc
            if not os.path.exists(self.file_path_safe):
                with open(self.file_path_safe, "wb") as f:
                    f.write(self.raw_data)
                logger.info(f"Đã tạo bản sao lưu ban đầu: {self.file_path_safe}")
        except Exception as e:
            logger.error(f"Lỗi safe-write cho '{self.path}': {e}")

    # CÁC PHƯƠNG THỨC PHÒNG THỦ TƯƠNG THÍCH HỆ THỐNG TAB & TEXT EDITOR CỦA VNCODE
    def toPlainText(self) -> str:
        return self.section_code_dicompiled.toPlainText() if hasattr(self, 'section_code_dicompiled') else self.text_hex_original.toPlainText()

    def setPlainText(self, text: str) -> None:
        pass

    def textCursor(self):
        return self.section_code_dicompiled.textCursor() if hasattr(self, 'section_code_dicompiled') else self.text_hex_original.textCursor()

    def selectAll(self) -> None:
        if hasattr(self, 'section_code_dicompiled') and self.section_code_dicompiled.hasFocus():
            self.section_code_dicompiled.selectAll()
        else:
            self.text_hex_original.selectAll()

    def is_binary_editor(self) -> bool:
        return True

    def get_status_info(self) -> str:
        return f"Hex & ASM Editor: {len(self.raw_data):,} bytes"

class Web_editor(QWidget):
    def __init__(self, parent):
        super().__init__(parent)

class Image_editor(QWidget):
    """
    Trình xem và hiển thị thông tin ảnh dành cho VNCode.
    Kế thừa từ QWidget để tích hợp hoàn hảo vào hệ thống QTabWidget.
    Hỗ trợ zoom, pan, xem kích thước, metadata, dung lượng file.
    """
    def __init__(self, parent=None, path=""):
        super().__init__(parent)
        self.path = path
        self.ext = os.path.splitext(path)[1].lower() if path else ""
        self.is_binary = True
        self.is_code_editor = False
        self.file_info = QFileInfo(path) if path else None
        self.info = {}
        
        if self.path:
            self.setProperty("file_path", os.path.abspath(self.path))

        # Khởi tạo giao diện chính
        self.layout_root = QHBoxLayout(self)
        self.layout_root.setContentsMargins(6, 6, 6, 6)
        self.layout_root.setSpacing(8)

        # Cụm hiển thị ảnh
        self.scene = QGraphicsScene(self)
        self.image_view = ImageViewer(self.scene, self)
        self.layout_root.addWidget(self.image_view, 1)

        # Cụm thanh thông tin (Sidebar bên phải)
        self.group_layout_image = QGroupBox("Thông tin ảnh")
        self.group_layout_image.setFixedWidth(280)
        self.group_layout_image.setStyleSheet("""
            QGroupBox {
                background-color: #252526;
                color: #569cd6;
                font-weight: bold;
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                margin-top: 10px;
                padding: 12px 8px 8px 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #cccccc;
                font-size: 12px;
                padding: 2px;
            }
            QPushButton {
                background-color: #333333;
                color: #ffffff;
                border: 1px solid #444444;
                border-radius: 4px;
                padding: 4px 8px;
            }
            QPushButton:hover {
                background-color: #007acc;
            }
        """)
        self.layout_image_information = QVBoxLayout(self.group_layout_image)
        self.layout_image_information.setSpacing(6)
        self.layout_root.addWidget(self.group_layout_image)

        # Thanh công cụ zoom thu nhỏ/phóng to/reset
        btn_layout = QHBoxLayout()
        self.btn_zoom_in = QPushButton("Zoom +")
        self.btn_zoom_out = QPushButton("Zoom -")
        self.btn_zoom_reset = QPushButton("Reset")
        self.btn_zoom_in.clicked.connect(lambda: self.image_view.scale(1.2, 1.2))
        self.btn_zoom_out.clicked.connect(lambda: self.image_view.scale(1.0 / 1.2, 1.0 / 1.2))
        self.btn_zoom_reset.clicked.connect(self.reset_zoom)
        btn_layout.addWidget(self.btn_zoom_in)
        btn_layout.addWidget(self.btn_zoom_out)
        btn_layout.addWidget(self.btn_zoom_reset)
        self.layout_image_information.addLayout(btn_layout)

        # Tải ảnh và hiển thị thông tin
        self.load_image()
        self.update_information()

    def load_image(self):
        if not self.path or not os.path.exists(self.path):
            raise EditorInitializationError(f"File không tồn tại: {self.path}")

        self.pixmap = QPixmap(self.path)
        if self.pixmap.isNull():
            raise EditorInitializationError(f"Định dạng ảnh không được hỗ trợ hoặc file bị hỏng: {self.path}")

        self.scene.clear()
        self.pixmap_item = self.scene.addPixmap(self.pixmap)
        self.image_view.setSceneRect(QRectF(self.pixmap.rect()))

    def reset_zoom(self):
        self.image_view.resetTransform()
        if hasattr(self, 'pixmap') and not self.pixmap.isNull():
            self.image_view.setSceneRect(QRectF(self.pixmap.rect()))

    def update_information(self):
        if not self.file_info or not self.file_info.exists():
            return
            
        reader = QImageReader(self.path)
        img_size = reader.size() if reader.canRead() else (self.pixmap.size() if hasattr(self, 'pixmap') else QSize(0, 0))

        self.info['name'] = self.file_info.fileName()
        self.info['ext'] = self.ext
        self.info['path'] = self.path
        
        # Format ngày tháng an toàn
        last_mod = self.file_info.lastModified()
        self.info['last modified'] = last_mod.toString("yyyy-MM-dd HH:mm:ss") if last_mod.isValid() else "N/A"
        
        created = self.file_info.birthTime()
        self.info['created date'] = created.toString("yyyy-MM-dd HH:mm:ss") if created.isValid() else "N/A"

        # Format dung lượng
        size_bytes = self.file_info.size()
        if size_bytes < 1024:
            self.info['size'] = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            self.info['size'] = f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            self.info['size'] = f"{size_bytes / (1024 * 1024):.2f} MB"
        else:
            self.info['size'] = f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

        self.info['width'] = str(img_size.width())
        self.info['height'] = str(img_size.height())
        self.info['resolution'] = f"{img_size.width()} × {img_size.height()}"

        # Hiển thị thông tin
        fields = [
            ("Tên file", self.info['name']),
            ("Kích thước", self.info['resolution']),
            ("Dung lượng", self.info['size']),
            ("Định dạng", self.info['ext'].upper()),
            ("Ngày tạo", self.info['created date']),
            ("Sửa đổi", self.info['last modified']),
            ("Đường dẫn", self.info['path']),
        ]

        for label_text, val in fields:
            lbl = QLabel(f"<b>{label_text}:</b> {val}")
            lbl.setWordWrap(True)
            self.layout_image_information.addWidget(lbl)

        self.layout_image_information.addStretch(1)

    # Các phương thức phòng thủ để tương thích an toàn với hệ thống tab & text editor của VNCode
    def toPlainText(self) -> str:
        return ""

    def setPlainText(self, text: str) -> None:
        pass

    def textCursor(self):
        return None

    def selectAll(self) -> None:
        pass

    def is_binary_editor(self) -> bool:
        return True

    def get_status_info(self) -> str:
        if hasattr(self, 'pixmap') and not self.pixmap.isNull():
            return f"Ảnh: {self.pixmap.width()}x{self.pixmap.height()} px | {self.info.get('size', '')}"
        return "Trình xem ảnh"

class Sound_Editor(QWidget):
    """
    Trình xem và phát âm thanh dành cho VNCode.
    Kế thừa từ QWidget để tích hợp hoàn hảo vào hệ thống QTabWidget.
    Tương thích chuẩn PyQt5 (QMediaPlayer, QMediaContent).
    Hỗ trợ phát, tạm dừng, dừng, tua thanh trượt (seek), chỉnh âm lượng nội bộ,
    và hiển thị thông tin metadata đầy đủ với giao diện Dark Theme chuẩn VNCode.
    """
    def __init__(self, *args, **kwargs):
        parent = kwargs.pop("parent", None)
        path = kwargs.pop("path", "")
        if args:
            if isinstance(args[0], QWidget) or args[0] is None:
                parent = args[0]
                if len(args) > 1:
                    path = args[1]
            else:
                path = str(args[0])
                if len(args) > 1 and (isinstance(args[1], QWidget) or args[1] is None):
                    parent = args[1]
        super().__init__(parent)
        self.path = path or ""
        self.ext = os.path.splitext(self.path)[1].lower() if self.path else ""
        self.is_binary = True
        self.is_code_editor = False
        self.duration_ms = 0
        self.position_ms = 0
        self.is_slider_tracking = False
        self.info = {}
        
        if self.path:
            self.setProperty("file_path", os.path.abspath(self.path))
            self.file_info = QFileInfo(self.path)
        else:
            self.file_info = None

        # Khởi tạo QMediaPlayer chuẩn PyQt5
        self.player = QMediaPlayer(self)
        self.player.setNotifyInterval(100)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.stateChanged.connect(self._on_state_changed)
        self.player.error.connect(self._on_player_error)

        # Xây dựng giao diện
        self._init_ui()

        # Nạp dữ liệu âm thanh và thông tin
        if self.path:
            self.load_sound()
            self.update_information()

    def _init_ui(self):
        # Bố cục chính chia 2 cột: Trình phát bên trái, Metadata bên phải
        self.layout_root = QHBoxLayout(self)
        self.layout_root.setContentsMargins(12, 12, 12, 12)
        self.layout_root.setSpacing(12)

        # --- BÊN TRÁI: KHU VỰC ĐIỀU KHIỂN PHÁT NHẠC ---
        self.group_player = QGroupBox("Trình phát âm thanh")
        self.group_player.setStyleSheet("""
            QGroupBox {
                background-color: #1e1e1e;
                color: #569cd6;
                font-weight: bold;
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                margin-top: 10px;
                padding: 16px 14px 14px 14px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 12px;
                padding: 0 4px;
            }
            QLabel {
                color: #cccccc;
            }
            QPushButton {
                background-color: #333333;
                color: #ffffff;
                border: 1px solid #444444;
                border-radius: 4px;
                padding: 6px 14px;
                font-size: 13px;
                font-weight: 500;
            }
            QPushButton:hover {
                background-color: #007acc;
                border-color: #007acc;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QSlider::groove:horizontal {
                height: 6px;
                background: #333333;
                border-radius: 3px;
            }
            QSlider::sub-page:horizontal {
                background: #007acc;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #ffffff;
                border: 1px solid #007acc;
                width: 14px;
                margin-top: -4px;
                margin-bottom: -4px;
                border-radius: 7px;
            }
            QSlider::handle:horizontal:hover {
                background: #0098ff;
            }
        """)
        self.layout_player = QVBoxLayout(self.group_player)
        self.layout_player.setSpacing(14)
        self.layout_root.addWidget(self.group_player, 1)

        # 1. Header: Icon & Tiêu đề bài hát
        header_layout = QHBoxLayout()
        self.lbl_icon = QLabel("🎵")
        self.lbl_icon.setStyleSheet("font-size: 36px; padding-right: 8px;")
        header_layout.addWidget(self.lbl_icon)

        title_col = QVBoxLayout()
        file_name = self.file_info.fileName() if self.file_info else "Không có file"
        self.lbl_title = QLabel(file_name)
        self.lbl_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #ffffff;")
        self.lbl_title.setWordWrap(True)
        title_col.addWidget(self.lbl_title)

        self.lbl_status = QLabel("Sẵn sàng")
        self.lbl_status.setStyleSheet("color: #858585; font-size: 12px;")
        title_col.addWidget(self.lbl_status)
        header_layout.addLayout(title_col, 1)
        self.layout_player.addLayout(header_layout)

        # 2. Timeline slider & thời gian
        timeline_layout = QHBoxLayout()
        self.lbl_time_cur = QLabel("00:00")
        self.lbl_time_cur.setStyleSheet("color: #9cdcfe; font-family: monospace; font-size: 12px;")
        timeline_layout.addWidget(self.lbl_time_cur)

        self.slider_audio = QSlider(Qt.Horizontal)
        self.slider_audio.setRange(0, 0)
        self.slider_audio.sliderPressed.connect(self._on_slider_pressed)
        self.slider_audio.sliderMoved.connect(self._on_slider_moved)
        self.slider_audio.sliderReleased.connect(self._on_slider_released)
        timeline_layout.addWidget(self.slider_audio, 1)

        self.lbl_time_total = QLabel("00:00")
        self.lbl_time_total.setStyleSheet("color: #858585; font-family: monospace; font-size: 12px;")
        timeline_layout.addWidget(self.lbl_time_total)
        self.layout_player.addLayout(timeline_layout)

        # 3. Nút điều khiển (Tua -5s, Play / Pause, Stop, Tua +5s)
        controls_layout = QHBoxLayout()
        controls_layout.setSpacing(10)

        self.btn_rewind = QPushButton("⏪ -5s")
        self.btn_rewind.clicked.connect(lambda: self.seek_relative(-5000))
        controls_layout.addWidget(self.btn_rewind)

        self.btn_play = QPushButton("▶ Phát")
        self.btn_play.setStyleSheet("min-width: 90px; font-weight: bold;")
        self.btn_play.clicked.connect(self.toggle_play)
        controls_layout.addWidget(self.btn_play)

        self.btn_stop = QPushButton("⏹ Dừng")
        self.btn_stop.clicked.connect(self.stop_sound)
        controls_layout.addWidget(self.btn_stop)

        self.btn_forward = QPushButton("⏩ +5s")
        self.btn_forward.clicked.connect(lambda: self.seek_relative(5000))
        controls_layout.addWidget(self.btn_forward)

        controls_layout.addStretch(1)
        self.layout_player.addLayout(controls_layout)

        # 4. Thanh âm lượng độc lập
        volume_layout = QHBoxLayout()
        volume_layout.setSpacing(8)
        self.lbl_vol_icon = QLabel("🔊 Âm lượng:")
        self.lbl_vol_icon.setStyleSheet("color: #cccccc; font-size: 12px;")
        volume_layout.addWidget(self.lbl_vol_icon)

        self.slider_volume = QSlider(Qt.Horizontal)
        self.slider_volume.setRange(0, 100)
        self.slider_volume.setValue(70)
        self.slider_volume.setFixedWidth(140)
        self.slider_volume.valueChanged.connect(self._on_volume_changed)
        volume_layout.addWidget(self.slider_volume)

        self.lbl_vol_val = QLabel("70%")
        self.lbl_vol_val.setStyleSheet("color: #9cdcfe; font-family: monospace; font-size: 12px; min-width: 35px;")
        volume_layout.addWidget(self.lbl_vol_val)

        volume_layout.addStretch(1)
        self.layout_player.addLayout(volume_layout)

        self.layout_player.addStretch(1)

        # --- BÊN PHẢI: KHU VỰC THÔNG TIN FILE (METADATA SIDEBAR) ---
        self.group_info = QGroupBox("Thông tin âm thanh")
        self.group_info.setFixedWidth(280)
        self.group_info.setStyleSheet("""
            QGroupBox {
                background-color: #252526;
                color: #569cd6;
                font-weight: bold;
                border: 1px solid #3c3c3c;
                border-radius: 6px;
                margin-top: 10px;
                padding: 12px 8px 8px 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
            }
            QLabel {
                color: #cccccc;
                font-size: 12px;
                padding: 2px;
            }
        """)
        self.layout_info = QVBoxLayout(self.group_info)
        self.layout_info.setSpacing(6)
        self.layout_root.addWidget(self.group_info)

    @staticmethod
    def format_time(ms: int) -> str:
        if ms <= 0:
            return "00:00"
        seconds = ms // 1000
        mins = seconds // 60
        secs = seconds % 60
        hours = mins // 60
        if hours > 0:
            mins = mins % 60
            return f"{hours:02d}:{mins:02d}:{secs:02d}"
        return f"{mins:02d}:{secs:02d}"

    def load_sound(self):
        if not self.path or not os.path.exists(self.path):
            raise EditorInitializationError(f"File không tồn tại: {self.path}")

        try:
            content = QMediaContent(QUrl.fromLocalFile(os.path.abspath(self.path)))
            self.player.setMedia(content)
            self.player.setVolume(self.slider_volume.value())
        except Exception as e:
            raise EditorInitializationError(f"Lỗi nạp file âm thanh '{self.path}': {e}") from e

    def update_information(self):
        if not self.file_info or not self.file_info.exists():
            return

        self.info['name'] = self.file_info.fileName()
        self.info['ext'] = self.ext
        self.info['path'] = self.path

        last_mod = self.file_info.lastModified()
        self.info['last modified'] = last_mod.toString("yyyy-MM-dd HH:mm:ss") if last_mod.isValid() else "N/A"

        created = self.file_info.birthTime()
        self.info['created date'] = created.toString("yyyy-MM-dd HH:mm:ss") if created.isValid() else "N/A"

        size_bytes = self.file_info.size()
        if size_bytes < 1024:
            self.info['size'] = f"{size_bytes} B"
        elif size_bytes < 1024 * 1024:
            self.info['size'] = f"{size_bytes / 1024:.2f} KB"
        elif size_bytes < 1024 * 1024 * 1024:
            self.info['size'] = f"{size_bytes / (1024 * 1024):.2f} MB"
        else:
            self.info['size'] = f"{size_bytes / (1024 * 1024 * 1024):.2f} GB"

        self.info['duration'] = self.format_time(self.duration_ms)

        fields = [
            ("Tên file", self.info['name']),
            ("Định dạng", self.info['ext'].upper()),
            ("Dung lượng", self.info['size']),
            ("Thời lượng", self.info['duration']),
            ("Ngày tạo", self.info['created date']),
            ("Sửa đổi", self.info['last modified']),
            ("Đường dẫn", self.info['path']),
        ]

        while self.layout_info.count():
            item = self.layout_info.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for label_text, val in fields:
            lbl = QLabel(f"<b>{label_text}:</b> {val}")
            lbl.setWordWrap(True)
            if label_text == "Thời lượng":
                self.lbl_duration_info = lbl
            self.layout_info.addWidget(lbl)

        self.layout_info.addStretch(1)

    def toggle_play(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def play_sound(self):
        self.player.play()

    def stop_sound(self):
        if self.player:
            self.player.stop()
            self.player.setPosition(0)
            if hasattr(self, 'slider_audio'):
                self.slider_audio.setValue(0)
            if hasattr(self, 'lbl_time_cur'):
                self.lbl_time_cur.setText("00:00")

    def seek_relative(self, offset_ms: int):
        new_pos = max(0, min(self.duration_ms, self.player.position() + offset_ms))
        self.player.setPosition(new_pos)

    def _on_slider_pressed(self):
        self.is_slider_tracking = True

    def _on_slider_moved(self, pos: int):
        self.lbl_time_cur.setText(self.format_time(pos))

    def _on_slider_released(self):
        self.is_slider_tracking = False
        self.player.setPosition(self.slider_audio.value())

    def _on_volume_changed(self, val: int):
        self.player.setVolume(val)
        self.lbl_vol_val.setText(f"{val}%")
        if val == 0:
            self.lbl_vol_icon.setText("🔇 Âm lượng:")
        elif val < 50:
            self.lbl_vol_icon.setText("🔉 Âm lượng:")
        else:
            self.lbl_vol_icon.setText("🔊 Âm lượng:")

    def _on_position_changed(self, pos: int):
        self.position_ms = pos
        if not self.is_slider_tracking:
            self.slider_audio.setValue(pos)
            self.lbl_time_cur.setText(self.format_time(pos))

    def _on_duration_changed(self, duration: int):
        self.duration_ms = duration
        self.slider_audio.setRange(0, duration)
        formatted = self.format_time(duration)
        self.lbl_time_total.setText(formatted)
        if hasattr(self, 'lbl_duration_info'):
            self.lbl_duration_info.setText(f"<b>Thời lượng:</b> {formatted}")

    def _on_state_changed(self, state):
        if state == QMediaPlayer.PlayingState:
            self.btn_play.setText("⏸ Tạm dừng")
            self.lbl_status.setText("Đang phát")
            self.lbl_status.setStyleSheet("color: #4ec9b0; font-size: 12px; font-weight: bold;")
        elif state == QMediaPlayer.PausedState:
            self.btn_play.setText("▶ Tiếp tục")
            self.lbl_status.setText("Tạm dừng")
            self.lbl_status.setStyleSheet("color: #ce9178; font-size: 12px; font-weight: bold;")
        else:
            self.btn_play.setText("▶ Phát")
            self.lbl_status.setText("Đã dừng")
            self.lbl_status.setStyleSheet("color: #858585; font-size: 12px;")

    def _on_player_error(self):
        err_msg = self.player.errorString() or "Lỗi phát âm thanh không xác định"
        self.lbl_status.setText(f"Lỗi: {err_msg}")
        self.lbl_status.setStyleSheet("color: #f14c4c; font-size: 12px; font-weight: bold;")

    def closeEvent(self, event):
        self.stop_sound()
        if self.player:
            self.player.setMedia(QMediaContent())
        super().closeEvent(event)

    # CÁC PHƯƠNG THỨC PHÒNG THỦ TƯƠNG THÍCH HỆ THỐNG TAB & TEXT EDITOR CỦA VNCODE
    def toPlainText(self) -> str:
        return ""

    def setPlainText(self, text: str) -> None:
        pass

    def textCursor(self):
        return None

    def selectAll(self) -> None:
        pass

    def is_binary_editor(self) -> bool:
        return True

    def get_status_info(self) -> str:
        cur = self.format_time(self.position_ms)
        total = self.format_time(self.duration_ms)
        size_str = self.info.get('size', '')
        return f"Âm thanh: {cur} / {total} | {size_str}"


class Main(QMainWindow):
    LANG_KEYWORDS = {
        'cpp': {
            'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'default', 'break', 'continue',
            'return', 'struct', 'class', 'union', 'enum', 'public', 'private', 'protected',
            'new', 'delete', 'const', 'static', 'extern',
            'inline', 'namespace', 'using', 'template', 'typename', 'decltype',
            'typedef', 'sizeof', 'volatile', 'register', 'goto',
        },
    }
    
    def _get_lang_from_ext(self, ext: str) -> str:
        """Map file extension to language key for keyword filtering."""
        ext_map = {
            '.c': 'cpp', '.cpp': 'cpp', '.cc': 'cpp', '.h': 'cpp', '.hpp': 'cpp',
            '.py': 'python',
            '.java': 'java',
            '.js': 'javascript', '.jsx': 'javascript', '.ts': 'javascript', '.tsx': 'javascript',
            '.go': 'go',
            '.rs': 'rust',
            '.cs': 'c#',
            '.html': "HTML",
            ".css": 'CSS',
        }
        return ext_map.get(ext, '')
    
    def _get_non_lang_from_ext(self) -> Dict[str, List]:
        """Map danh sách định dạng không phải code (ảnh / âm thanh / nhị phân)"""
        non_ext_lang = {
            "ext_image": [
                ".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".ico",
                ".pbm", ".pgm", ".ppm", ".xbm", ".xpm", ".tga", ".dds", ".svg"
            ],
            "ext_sound": [
                ".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac", ".opus",
                ".wma", ".aiff", ".aif", ".caf", ".mid", ".midi", ".mod",
                ".s3m", ".xm", ".it"
            ],
            "ext_binary": [
                ".bin", ".hex", ".blk", ".dat", ".raw", ".exe", ".dll", ".so", ".o", ".obj", ".class"
            ]
        }
        return non_ext_lang
    
    def check_non_lang_from_ext(self, ext: str = "") -> bool:
        """Kiểm tra xem ext có thuộc nhóm file không phải code không"""
        if not ext:
            return False
        non_ext_lang = self._get_non_lang_from_ext()
        for key, value in non_ext_lang.items():
            if ext.lower() in value:
                return True
        return False

    # --------------------------------------------------------------------------
    # HỆ THỐNG ĐĂNG KÝ VÀ QUẢN LÝ NON-CODE EDITORS (DỄ DÀNG MỞ RỘNG)
    # --------------------------------------------------------------------------
    def _init_non_code_editors(self):
        """Khởi tạo registry cho các editor không phải code"""
        self.non_code_editor_registry = {}
        
        # Mặc định đăng ký Image_editor cho toàn bộ định dạng ảnh
        image_extensions = self._get_non_lang_from_ext().get("ext_image", [])
        self.register_non_code_editor(image_extensions, Image_editor)

        # Mặc định đăng ký Sound_editor cho toàn bộ định dạnh âm thanh
        sound_extensions_fallback = self._get_non_lang_from_ext().get("ext_sound", [])
        self.register_non_code_editor(sound_extensions_fallback, Sound_Editor)

        # Mặc định đăng ký B2_ASM_C_CPP cho toàn bộ định dạng nhị phân/hex
        binary_extensions = self._get_non_lang_from_ext().get("ext_binary", [])
        self.register_non_code_editor(binary_extensions, B2_ASM_C_CPP)

    def register_non_code_editor(self, extensions, editor_factory):
        """
        Đăng ký một class hoặc factory cho các định dạng file không phải code.
        Khi tương lai cần thêm bất kỳ editor nào khác (Audio_editor, Hex_editor,...):
        chỉ cần gọi self.register_non_code_editor(['.mp3', '.wav'], Audio_editor).
        """
        if isinstance(extensions, str):
            extensions = [extensions]
        for ext in extensions:
            self.non_code_editor_registry[ext.lower()] = editor_factory

    def is_non_code_file(self, ext: str) -> bool:
        """Kiểm tra xem đuôi file có editor chuyên dụng (non-code) đã đăng ký không"""
        if not ext:
            return False
        if not hasattr(self, 'non_code_editor_registry'):
            self._init_non_code_editors()
        return ext.lower() in self.non_code_editor_registry

    def create_non_code_editor(self, file_path: str, ext: str):
        """
        Tạo non-code editor tương ứng với file.
        Có xử lý exception rõ ràng để bắt lỗi và mở rộng dễ dàng trong tương lai.
        """
        ext = ext.lower()
        if not self.is_non_code_file(ext):
            raise UnsupportedEditorError(f"Chưa có editor hỗ trợ định dạng '{ext}'.")

        factory = self.non_code_editor_registry[ext]
        try:
            editor = factory(path=file_path)
            return editor
        except NonCodeEditorError:
            raise
        except Exception as e:
            logger.error(f"Lỗi khởi tạo non-code editor cho '{file_path}': {e}")
            raise EditorInitializationError(f"Không thể mở file bằng non-code editor: {e}") from e

    def get_buffer_symbols(self, text: str, cursor_pos: int = 0, prefix: str = "", lang: str = None) -> list[tuple[str, str]]:
        """Lấy tất cả identifier có trong file, phân loại theo scope, ưu tiên gần cursor"""
        if lang == "cpp" or lang == "c":
            return self.get_buffer_symbols_cpp(text, cursor_pos, prefix, lang)
        symbols = defaultdict(set)  # type -> set[symbol]
        lines = text.splitlines()
        
        # Ensure valid line index
        if cursor_pos > len(text): cursor_pos = len(text)
        current_line = text[:cursor_pos].count('\n')

        if lang == "python":
            import ast
            try:
                tree = ast.parse(text)
                for node in ast.walk(tree):
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols['function'].add(node.name)
                    elif isinstance(node, ast.ClassDef):
                        symbols['class'].add(node.name)
                        for body_item in node.body:
                            if isinstance(body_item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                                symbols['method'].add(body_item.name)
                    elif isinstance(node, ast.Assign):
                        for t in node.targets:
                            if isinstance(t, ast.Name):
                                symbols['variable'].add(t.id)
                            elif isinstance(t, ast.Attribute):
                                symbols['variable'].add(t.attr)
                    elif isinstance(node, ast.AnnAssign):
                        if isinstance(node.target, ast.Name):
                            symbols['variable'].add(node.target.id)
                        elif isinstance(node.target, ast.Attribute):
                            symbols['variable'].add(node.target.attr)
                    elif isinstance(node, (ast.Import, ast.ImportFrom)):
                        for alias in node.names:
                            name = alias.asname or alias.name
                            if "." in name:
                                name = name.split(".")[-1]
                            symbols['import'].add(name)
            except Exception:
                pass # Fallback to regex if AST fails (e.g. syntax error while typing)

        if not symbols: # If not Python or AST fails, use general regex
            scope_level = 0
            in_class = False
            in_function = False
            for line_num, line in enumerate(lines):
                stripped = line.strip()
                if not stripped:
                    continue
                if lang in ["python", "nim", "yaml", "txt"]:
                    scope_level = (len(line) - len(line.lstrip())) // 4 # Estimate each indent as 4 spaces
                else:
                    scope_level += line.count('{') - line.count('}')


                # Detect class/struct/enum
                class_pat = r'^\s*(class|struct|enum)\s+([a-zA-Z_][a-zA-Z0-9_]*)'
                if re.match(class_pat, stripped):
                    match = re.search(class_pat, stripped)
                    if match:
                        name = match.group(2)
                        symbols['class/struct'].add(name)
                        in_class = True
                        continue

                # Detect function/method
                func_pat = r'^\s*(?:[\w:]+\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)\s*(const)?\s*\{?'
                if re.match(func_pat, stripped):
                    match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', stripped)
                    if match:
                        name = match.group(1)
                        symbols['function'].add(name)
                        in_function = True
                        continue

                # Detect variables (global/member/local/parameter)
                var_pat = r'(?:const\s+)?(?:unsigned\s+)?(?:\w+(?:\s*\*|\s*&)?\s+)+([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:=|[;,)])'
                matches = re.finditer(var_pat, line)
                for match in matches:
                    name = match.group(1)
                    if in_class and scope_level > 0:
                        symbols['member_var'].add(name)
                    elif scope_level == 0:
                        symbols['global_var'].add(name)
                    elif in_function:
                        symbols['local_var'].add(name)
                    else:
                        symbols['local_var'].add(name)

                # Parameters in function (in parentheses)
                if '(' in line and ')' in line and in_function:
                    param_part = re.search(r'\(([^)]*)\)', line)
                    if param_part:
                        params = param_part.group(1)
                        param_matches = re.findall(r'(?:const\s+)?(?:\w+\s*\*?\s*&\s*)?([a-zA-Z_][a-zA-Z0-9_]*)', params)
                        for p in param_matches:
                            if p:
                                symbols['parameter'].add(p)

        kw_suggestions = []
        sym_suggestions = []
        
        # 1. Add language keywords (prioritize LSP extension if available)
        if lang:
            kw_list = set()
            
            # Calculate line and character position for LSP server
            line_num = text[:cursor_pos].count('\n')
            lines_before_cursor = text[:cursor_pos].split('\n')
            char_in_line = len(lines_before_cursor[-1]) if lines_before_cursor else 0
            
            # TRY LSP EXTENSION FIRST
            try:
                from api import get_lsp_aware_suggestions
                if hasattr(self, 'extension_hooks') and self.extension_hooks:
                    lsp_suggestions = get_lsp_aware_suggestions(lang, prefix, self.extension_hooks, text, line_num, char_in_line)
                    if lsp_suggestions:
                        logger.debug(f"Using LSP suggestions for {lang}: {len(lsp_suggestions)} items")
                        for lsp_kw in lsp_suggestions:
                            kw_suggestions.append((lsp_kw, lsp_kw))
            except Exception as e:
                logger.debug(f"LSP suggestions error: {e}")
            
            # FALLBACK TO DEFAULT SYNTAX_INFO
            if not kw_suggestions:
                # Prioritize standard set in LANG_KEYWORDS
                if lang in self.LANG_KEYWORDS:
                    kw_list.update(self.LANG_KEYWORDS[lang])
                # Add from SYNTAX_INFO (used for both panel and suggestion)
                if lang in SYNTAX_INFO:
                    parts = SYNTAX_INFO[lang].split(",")
                    kw_list.update([p.strip() for p in parts if p.strip()])
                
                # Map 'cpp' -> 'c'/'c++' keywords if needed
                if lang == "cpp":
                    for alt in ["c", "c++"]:
                        if alt in SYNTAX_INFO:
                            parts = SYNTAX_INFO[alt].split(",")
                            kw_list.update([p.strip() for p in parts if p.strip()])

                for kw in kw_list:
                    if kw.lower().startswith(prefix.lower()):
                        kw_suggestions.append((kw, kw))

        # 2. Add identifiers from buffer
        for typ, sym_set in symbols.items():
            for real_name in sym_set:
                if real_name.lower().startswith(prefix.lower()):
                    sym_suggestions.append((real_name, real_name))

        # Prioritize symbols (non-keywords) near cursor (±80 lines)
        recent_lines = lines[max(0, current_line-80):current_line+80]
        recent_text = '\n'.join(recent_lines)
        recent_symbols = [s for s in sym_suggestions if s[0] in recent_text]

        # Combine priorities: Near symbols -> Other symbols -> Keywords, remove duplicates, limit
        final = list(dict.fromkeys(recent_symbols + sym_suggestions + kw_suggestions))
        
        # 3. Add snippets from extensions
        ext_snippets = getattr(self, "extension_snippets", {}).get(lang, [])
        for prefix_snip, body, desc in ext_snippets:
            if prefix_snip.lower().startswith(prefix.lower()):
                # Return (insert_text, display_label)
                # UserRole contains insert_text, DisplayRole contains display_label
                final.insert(0, (body, f"[EXT] {prefix_snip} ({desc})"))

        return final[:40]


    def _resolve_python_local_import_files(self, current_file_path: str, text: str) -> list[str]:
        """
        Resolve local python imports to file paths (best-effort).
        Chỉ resolve trong cùng thư mục workspace hiện tại (folder chứa main.py và subfolder).
        """
        import ast

        if not current_file_path:
            return []
        base_dir = Path(current_file_path).resolve().parent

        try:
            tree = ast.parse(text)
        except Exception:
            return []

        resolved: list[str] = []

        def try_add(p: Path):
            try:
                p = p.resolve()
            except Exception:
                return
            if p.exists() and p.is_file() and p.suffix.lower() == ".py":
                resolved.append(p.as_posix())

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    mod = (alias.name or "").strip()
                    if not mod or mod.startswith("."):
                        continue
                    # foo.bar -> foo/bar.py
                    p1 = base_dir / Path(*mod.split("."))
                    try_add(p1.with_suffix(".py"))
                    try_add(p1 / "__init__.py")
            elif isinstance(node, ast.ImportFrom):
                level = getattr(node, "level", 0) or 0
                mod = (node.module or "").strip()
                target_dir = base_dir
                for _ in range(level):
                    target_dir = target_dir.parent
                if mod:
                    p1 = target_dir / Path(*mod.split("."))
                    try_add(p1.with_suffix(".py"))
                    try_add(p1 / "__init__.py")

        # unique preserve order
        seen = set()
        out = []
        for p in resolved:
            if p not in seen and p != Path(current_file_path).resolve().as_posix():
                seen.add(p)
                out.append(p)
        return out
    def get_buffer_symbols_cpp(self, text: str, cursor_pos: int, prefix: str, lang: str = "cpp") -> list[tuple[str, str]]:
        """Phân loại và lấy tất cả symbols có trong file C/C++, ưu tiên theo ngữ cảnh cursor"""
        import re
        from collections import defaultdict

        symbols = defaultdict(set)  # type -> set[symbol]
        cpp_keywords = self.LANG_KEYWORDS.get('cpp', set())

        lines = text.splitlines()
        current_line = text[:cursor_pos].count('\n')  # current line of cursor

        in_class = False
        scope_level = 0
        in_function = False

        for line_num, line in enumerate(lines):
            stripped = line.strip()
            if not stripped:
                continue

            # Track scope {}
            scope_level += line.count('{') - line.count('}')

            # Detect class/struct
            if re.match(r'^\s*(class|struct)\s+([a-zA-Z_][a-zA-Z0-9_]*)', stripped):
                match = re.search(r'(class|struct)\s+([a-zA-Z_][a-zA-Z0-9_]*)', stripped)
                if match:
                    class_name = match.group(2)
                    symbols['class'].add(class_name)
                    in_class = True
                    continue

            # Detect function/method
            func_pattern = r'^\s*(?:[\w:]+\s+)?([a-zA-Z_][a-zA-Z0-9_]*)\s*\([^)]*\)\s*(const)?\s*(?:::\s*[a-zA-Z_][a-zA-Z0-9_]*)*\s*\{?'
            if re.match(func_pattern, stripped):
                match = re.search(r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\(', stripped)
                if match:
                    func_name = match.group(1)
                    symbols['function'].add(func_name)
                    in_function = True
                    continue

            # Detect variables (global, member, local, parameter)
            var_pattern = r'(?:const\s+)?(?:unsigned\s+)?(?:\w+(?:\s*\*|\s*&)?\s+)+([a-zA-Z_][a-zA-Z0-9_]*)\s*(?:=|[;,)])'
            matches = re.finditer(var_pattern, line)
            for match in matches:
                var_name = match.group(1)
                if in_class and scope_level > 0 and '{' in line:
                    symbols['member_var'].add(var_name)
                elif scope_level == 0:
                    symbols['global_var'].add(var_name)
                elif in_function:
                    symbols['local_var'].add(var_name)
                else:
                    symbols['local_var'].add(var_name)

            # Detect function parameters (within parentheses)
            if '(' in line and ')' in line:
                param_part = re.search(r'\(([^)]*)\)', line)
                if param_part:
                    params = param_part.group(1)
                    param_matches = re.findall(r'(?:const\s+)?(?:\w+\s*\*?\s*&\s*)?([a-zA-Z_][a-zA-Z0-9_]*)', params)
                    for p in param_matches:
                        if p and p not in cpp_keywords:
                            symbols['parameter'].add(p)

            # Detect include/using namespace (suggest header or namespace names)
            if '#include' in line:
                match = re.search(r'#include\s*[<"]?([^>"]+)[>"]?', line)
                if match:
                    header = match.group(1).split('/')[-1].split('.')[0]  # Extract header/file name only
                    symbols['include'].add(header)

            if 'using namespace' in line:
                match = re.search(r'using\s+namespace\s+([a-zA-Z_:]+);', line)
                if match:
                    ns = match.group(1)
                    symbols['namespace'].add(ns)

        # Filter by prefix
        kw_suggestions = []
        sym_suggestions = []
        
        # Calculate line and character position for LSP server
        line_num = text[:cursor_pos].count('\n')
        lines_before_cursor = text[:cursor_pos].split('\n')
        char_in_line = len(lines_before_cursor[-1]) if lines_before_cursor else 0
        
        # 1. Add Keywords
        for kw in cpp_keywords:
            if kw.lower().startswith(prefix.lower()):
                kw_suggestions.append((kw, kw))
        
        # TRY LSP EXTENSION FIRST
        try:
            from api import get_lsp_aware_suggestions
            if hasattr(self, 'extension_hooks') and self.extension_hooks:
                lsp_suggestions = get_lsp_aware_suggestions(lang, prefix, self.extension_hooks, text, line_num, char_in_line)
                if lsp_suggestions:
                    logger.debug(f"Using LSP suggestions for {lang}: {len(lsp_suggestions)} items")
                    for lsp_kw in lsp_suggestions:
                        kw_suggestions.insert(0, (lsp_kw, lsp_kw))
        except Exception as e:
            logger.debug(f"LSP suggestions error for C++: {e}")
        
        # FALLBACK TO SYNTAX_INFO
        if not any(s for s in kw_suggestions if 'LSP' not in str(s)):
            # Add from SYNTAX_INFO for C/C++
            for alt in ["c", "c++"]:
                if alt in SYNTAX_INFO:
                    parts = SYNTAX_INFO[alt].split(",")
                    for p in parts:
                        p = p.strip()
                        if p and p.lower().startswith(prefix.lower()):
                            kw_suggestions.append((p, p))

        # 2. Add Symbols
        for typ, sym_set in symbols.items():
            for s in sym_set:
                if s.lower().startswith(prefix.lower()):
                    sym_suggestions.append((s, s))

        # Prioritize symbols (non-keywords) near cursor (within ±50 lines)
        recent_lines = lines[max(0, current_line-50):current_line+50]
        recent_text = '\n'.join(recent_lines)
        recent_symbols = [s for s in sym_suggestions if s[0] in recent_text]

        # Combine priorities: Near symbols -> Other symbols -> Keywords, remove duplicates
        final = list(dict.fromkeys(recent_symbols + sym_suggestions + kw_suggestions))
        
        # 3. Add snippets from extensions for cpp
        ext_snippets = getattr(self, "extension_snippets", {}).get("cpp", [])
        for prefix_snip, body, desc in ext_snippets:
            if prefix_snip.lower().startswith(prefix.lower()):
                final.insert(0, (body, f"[EXT] {prefix_snip} ({desc})"))

        return final[:40]

    def update_cursor_position(self):
        if self.tabFile.currentWidget():
            editor = self.tabFile.currentWidget()
            if hasattr(editor, 'textCursor') and editor.textCursor() is not None:
                cursor = editor.textCursor()
                line = cursor.blockNumber() + 1
                col = cursor.columnNumber() + 1
                self.statusBar.showMessage(f"Ln: {line}, Col: {col}")
            elif hasattr(editor, 'get_status_info'):
                self.statusBar.showMessage(editor.get_status_info())
            else:
                self.statusBar.showMessage("")

    def select_all_text(self):
        if self.tabFile.currentWidget():
            editor = self.tabFile.currentWidget()
            if hasattr(editor, 'selectAll'):
                editor.selectAll()

    def copy_text(self):
        if self.tabFile.currentWidget():
            editor = self.tabFile.currentWidget()
            if hasattr(editor, 'textCursor') and editor.textCursor() is not None:
                cursor = editor.textCursor()
                if cursor.hasSelection():
                    selected_text = cursor.selectedText()
                    QApplication.clipboard().setText(selected_text)
                    self.statusBar.showMessage("Selected text copied to clipboard", 2000)
                else:
                    self.statusBar.showMessage("No text selected to copy", 2000)

    def paste_text(self):
        if self.tabFile.currentWidget():
            editor = self.tabFile.currentWidget()
            if hasattr(editor, 'textCursor') and editor.textCursor() is not None:
                clipboard_text = QApplication.clipboard().text()
                cursor = editor.textCursor()
                cursor.insertText(clipboard_text)
                self.statusBar.showMessage("Clipboard text pasted", 2000)

    def KeyPressEvent(self):
        self.shortcut = []

        shortcut_select_all = QShortcut(QKeySequence("Ctrl+A"), self)
        shortcut_select_all.activated.connect(self.select_all_text)
        self.shortcut.append(shortcut_select_all)

        shortcut_copy = QShortcut(QKeySequence("Ctrl+C"), self)
        shortcut_copy.activated.connect(self.copy_text)
        self.shortcut.append(shortcut_copy)

        shortcut_paste = QShortcut(QKeySequence("Ctrl+V"), self)
        shortcut_paste.activated.connect(self.paste_text)
        self.shortcut.append(shortcut_paste)

        shortcut_save = QShortcut(QKeySequence("Ctrl+S"), self)
        shortcut_save.activated.connect(self.save_file)
        self.shortcut.append(shortcut_save)

        shortcut_save_as = QShortcut(QKeySequence("Ctrl+Shift+S"), self)
        shortcut_save_as.activated.connect(self.save_as_file)
        self.shortcut.append(shortcut_save_as)

        shortcut_exit = QShortcut(QKeySequence("Alt+F4"), self)
        shortcut_exit.activated.connect(self.close)
        self.shortcut.append(shortcut_exit)

        shortcut_run = QShortcut(QKeySequence("F5"), self)
        shortcut_run.activated.connect(self.run_current_file)
        self.shortcut.append(shortcut_run)


    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("VNCode IDE")
        self._dir = Path(__file__).parent.as_posix()
        self.setWindowIcon(QIcon(resource_path("icon_VNCode.ico")))
        self.theme_color = "#1e1e1e"
        self.web_browser = "auto"
        self.setStyleSheet(f"""
        /* === Main Window === */
        QMainWindow, QWidget {{
            background-color: {self.theme_color};
            color: #d4d4d4;
        }}

        /* === Menu Bar === */
        QMenuBar {{
            background-color: #3c3c3c;
            color: #d4d4d4;
            border-bottom: 1px solid #007acc;
            padding: 2px;
            font-size: 13px;
        }}
        QMenuBar::item {{
            background-color: transparent;
            padding: 4px 10px;
        }}
        QMenuBar::item:selected {{
            background-color: #094771;
        }}
        QMenu {{
            background-color: #252526;
            color: #d4d4d4;
            border: 1px solid #3c3c3c;
        }}
        QMenu::item:selected {{
            background-color: #094771;
        }}
        QMenu::separator {{
            height: 1px;
            background-color: #3c3c3c;
        }}

        /* === Tab Widget === */
        QTabWidget::pane {{
            border-top: 1px solid #007acc;
            background-color: #1e1e1e;
        }}
        QTabBar {{
            background-color: #252526;
        }}
        QTabBar::tab {{
            background-color: #2d2d2d;
            color: #969696;
            padding: 6px 40px 6px 20px;
            border: none;
            border-right: 1px solid #252526;
            font-size: 13px;
            min-width: 1px;
        }}
        QTabBar::tab:selected {{
            background-color: #1e1e1e;
            color: #ffffff;
            border-bottom: 2px solid #007acc;
        }}
        QTabBar::tab:hover:!selected {{
            background-color: #383838;
            color: #d4d4d4;
        }}
        QTabBar::close-button {{
            image: url({resource_path("close.svg")});
            subcontrol-position: right;
            padding: 2px;
        }}
        QTabBar::close-button:hover {{
            image: url({resource_path("close_hover.svg")});
            background-color: #c42b1c;
            border-radius: 2px;
        }}

        /* === Text Editor === */
        QTextEdit {{
            background-color: #1e1e1e;
            color: #d4d4d4;
            border: none;
            selection-background-color: #264f78;
            selection-color: #ffffff;
            font-size: 14px;
            padding: 8px;
        }}

        /* === Scrollbar === */
        QScrollBar:vertical {{
            background-color: #1e1e1e;
            width: 14px;
            border: none;
        }}
        QScrollBar::handle:vertical {{
            background-color: #424242;
            min-height: 30px;
            border-radius: 0px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: #4f4f4f;
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}
        QScrollBar:horizontal {{
            background-color: #1e1e1e;
            height: 14px;
            border: none;
        }}
        QScrollBar::handle:horizontal {{
            background-color: #424242;
            min-width: 30px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: #4f4f4f;
        }}
        QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
            width: 0px;
        }}

        /* === MessageBox === */
        QMessageBox {{
            background-color: #252526;
            color: #d4d4d4;
        }}
        QPushButton {{
            background-color: #0e639c;
            color: #ffffff;
            border: none;
            padding: 5px 16px;
            font-size: 13px;
            border-radius: 2px;
        }}
        QPushButton:hover {{
            background-color: #1177bb;
        }}
        QPushButton:pressed {{
            background-color: #094771;
        }}

        /* === File Dialog === */
        QFileDialog {{
            background-color: #252526;
            color: #d4d4d4;
        }}
        """)
        self.resize(900, 650)
        self.last_current_text = ""
        self.current_file = None
        self.tab_file_paths = {}
        self.label = None
        self.syntax_view = None
        self.terminal_container = None
        self.terminal_tabs = None
        self.terminal_output = None
        self.process = None
        self.multi_processes = []
        self.ext_to_lang = {}
        self.extension_container = None
        self.extension_tabs = None
        self.syntax_timer = QTimer(self)
        self.syntax_timer.setSingleShot(True)
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.setStyleSheet("color: #d4d4d4; background-color: #252526;")
        for lang, exts in TYPE_FILE.items():
            for ext in exts:
                norm = ext.lower().lstrip(".")
                self.ext_to_lang[norm] = lang
                self.ext_to_lang[f".{norm}"] = lang
        self.syntax_timer.timeout.connect(self.update_syntax_panel)
        
        config = self._load_config()
        self.theme_color = config.get("theme_color", "#1e1e1e")
        self.web_browser = config.get("web_browser", "auto")
        self.auto_save_enabled = config.get("auto_save", False)
        self.header_markdown = config.get("header_markdown", DEFAULT_MARKDOWN_HEADER)
        
        # Snippets storage for extensions
        self.extension_snippets = defaultdict(list)
        
        # Marketplace dialog (created on demand)
        self.marketplace_dialog = None
        
        # Find functionality variables
        self.find_matches = []
        self.current_find_index = 0
        self.find_format = QTextCharFormat()
        self.find_format.setBackground(QColor("#FFFF00"))  # Yellow highlight
        self.find_format.setForeground(QColor("#000000"))  # Black text
        
        # Extension hooks (for runtime integration)
        self.extension_hooks = None
        
        # Non-code editors (Image_editor, etc.)
        self._init_non_code_editors()
        
        self.initUI()
        
        # Load and apply extensions (must be after initUI)
        self._load_extensions()

    def initUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        self.mainlayout = QVBoxLayout(central_widget)
        self.mainlayout.setContentsMargins(0, 0, 0, 0)
        self.mainlayout.setSpacing(0)
        
        self.menubar = QMenuBar(self)
        self.file_menu = self.menubar.addMenu("File")
        self.run_menu = self.menubar.addMenu("Run")
        self.settings_menu = self.menubar.addMenu("Settings")
        self.help_menu = self.menubar.addMenu("Help")
        self.about_action = self.help_menu.addAction("About")
        self.multicore_action = self.help_menu.addAction("Run Multi-core")
        self.open_action = self.file_menu.addAction("Open")
        self.new_action = self.file_menu.addAction("New")
        self.save_action = self.file_menu.addAction("Save")
        self.save_action.setShortcuts(QKeySequence("Ctrl+S"))
        self.save_as_action = self.file_menu.addAction("Save As")
        self.save_as_action.setShortcuts(QKeySequence("Ctrl+Shift+S"))
        self.rename_action = self.file_menu.addAction("Rename")
        self.delete_action = self.file_menu.addAction("Delete")
        
        self.file_menu.addSeparator()
        self.find_action = self.file_menu.addAction("Find")
        self.find_action.setShortcut(QKeySequence("Ctrl+F"))
        
        self.exit_action = self.file_menu.addAction("Exit")
        self.exit_action.setShortcut(QKeySequence("Alt+F4"))
        self.run_action = self.run_menu.addAction("Run Current File")
        self.run_action.setShortcut(QKeySequence("F5"))
        self.settings_action = self.settings_menu.addAction("Preferences")
        self.settings_action.setShortcuts(QKeySequence("Ctrl+Shift+P"))

        self.open_action.triggered.connect(self.open_file)
        self.new_action.triggered.connect(self.new_file)
        self.save_action.triggered.connect(self.save_file)
        self.save_as_action.triggered.connect(self.save_as_file)
        self.delete_action.triggered.connect(self.delete_file)
        self.exit_action.triggered.connect(self.exit_app)
        self.about_action.triggered.connect(self.about_app)
        self.rename_action.triggered.connect(self.rename_file)
        self.find_action.triggered.connect(self.show_find_widget)
        
        self.file_menu.addSeparator()
        self.auto_save_action = self.file_menu.addAction("Auto Save")
        self.auto_save_action.setCheckable(True)
        self.auto_save_action.setChecked(self.auto_save_enabled)
        self.auto_save_action.triggered.connect(self.toggle_auto_save)
        
        self.recovery_hex_action = self.file_menu.addAction("Recovery Hex")
        self.recovery_hex_action.setEnabled(False)  # Luôn disable khi file không phải là binary
        self.recovery_hex_action.triggered.connect(self.recovery_hex)
        self.file_menu.addSeparator()
        
        self.run_action.triggered.connect(self.run_current_file)
        self.settings_action.triggered.connect(self.open_settings)
        self.multicore_action.triggered.connect(self.run_multicore)

        # Extensions Menu
        self.ext_menu = self.menubar.addMenu("Extensions")
        self.market_action = self.ext_menu.addAction("Marketplace")
        self.market_action.triggered.connect(self.show_marketplace)
        
        self.ext_menu.addSeparator()
        self.toggle_ext_panel_action = self.ext_menu.addAction("Toggle Extension Panel (Ctrl+Shift+E)")
        self.toggle_ext_panel_action.setShortcut("Ctrl+Shift+E")
        self.toggle_ext_panel_action.triggered.connect(self.toggle_extension_panel)
        self.toggle_ext_panel_action.setCheckable(True)
        self.toggle_ext_panel_action.setChecked(False)  # Sidebar starts hidden
        
        self.tabFile = QTabWidget(self)
        self.tabFile.setTabsClosable(True)
        self.tabFile.setDocumentMode(True)
        self.tabFile.setElideMode(Qt.ElideNone)
        self.tabFile.tabCloseRequested.connect(self.close_tab)
        self.tabFile.currentChanged.connect(self.on_tab_changed)
        
        tab_bar = self.tabFile.tabBar()
        tab_bar.setExpanding(False)
        tab_bar.setElideMode(Qt.ElideNone)
        tab_bar.setUsesScrollButtons(True)
        # Store tab bar for later width adjustments
        self.tab_bar = tab_bar
        
        self.mainlayout.addWidget(self.menubar, 0)
        
        # Marketplace widget (not displayed directly - accessed via menu)
        self.marketplace = MarketplaceWidget(self)
        self.marketplace.theme_changed.connect(self.apply_ide_theme)
        self.marketplace.snippets_loaded.connect(self.register_extension_snippets)
        self.marketplace.setStyleSheet("background-color: #1e1e1e;")
        
        # --- Main Editor Area (Vertical Splitter) ---
        self.splitter = QSplitter(Qt.Vertical)
        self.splitter.setOpaqueResize(True)
        self.splitter.addWidget(self.tabFile)
        
        self.syntax_view = QListWidget(self)
        self.syntax_view.setFixedHeight(120)
        self.syntax_view.hide()
        self.syntax_view.itemDoubleClicked.connect(self.insert_syntax_from_list)
        self.splitter.addWidget(self.syntax_view)
        
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        
        # --- Sidebar (Marketplace content area, dark background) ---
        sidebar = QWidget()
        sidebar.setStyleSheet("background-color: #1e1e1e; border-right: 1px solid #3c3c3c;")
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)
        
        # Sidebar header
        sidebar_header = QWidget()
        sidebar_header.setFixedHeight(35)
        sidebar_header.setStyleSheet("background-color: #252526; border-bottom: 1px solid #3c3c3c;")
        header_layout = QHBoxLayout(sidebar_header)
        header_layout.setContentsMargins(8, 4, 4, 4)
        header_layout.setSpacing(0)
        
        self.sidebar_title = QLabel("Marketplace")
        self.sidebar_title.setStyleSheet("font-weight: bold; color: #cccccc; font-size: 13px;")
        header_layout.addWidget(self.sidebar_title)
        header_layout.addStretch()
        
        sidebar_close_btn = QPushButton("✕")
        sidebar_close_btn.setFixedSize(24, 24)
        sidebar_close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #858585;
                border: none;
                font-size: 14px;
                font-weight: bold;
                padding: 0px;
            }
            QPushButton:hover {
                background-color: #c42b1c;
                color: #ffffff;
                border-radius: 2px;
            }
        """)
        sidebar_close_btn.clicked.connect(self.toggle_extension_panel)
        header_layout.addWidget(sidebar_close_btn)
        
        sidebar_layout.addWidget(sidebar_header)
        
        # Marketplace widget in sidebar
        self.marketplace.setMinimumHeight(400)
        sidebar_layout.addWidget(self.marketplace, 1)
        
        self.sidebar = sidebar
        self.sidebar.setMinimumWidth(250)
        self.sidebar.setMaximumWidth(500)
        self.sidebar.hide()  # Hidden by default - shows marketplace when sidebar is shown
        
        # --- Main Horizontal Layout: Sidebar | Editor ---
        main_container = QWidget()
        main_layout = QHBoxLayout(main_container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.splitter, 1)
        
        # --- Find Widget (Search bar) ---
        self.find_widget = QWidget()
        self.find_widget.setFixedHeight(32)
        self.find_widget.setStyleSheet("background-color: #252526; border-top: 1px solid #3c3c3c;")
        find_layout = QHBoxLayout(self.find_widget)
        find_layout.setContentsMargins(4, 4, 4, 4)
        find_layout.setSpacing(4)
        
        # Find input field (left)
        self.find_input = QLineEdit()
        self.find_input.setPlaceholderText("Find in current file...")
        self.find_input.setStyleSheet("""
            QLineEdit {
                background-color: #3c3c3c;
                color: #d4d4d4;
                border: 1px solid #555555;
                border-radius: 3px;
                padding: 4px;
                font-size: 12px;
            }
            QLineEdit:focus {
                border: 1px solid #007acc;
            }
        """)
        self.find_input.textChanged.connect(self.on_find_text_changed)
        self.find_input.returnPressed.connect(self.find_next)
        find_layout.addWidget(self.find_input)
        
        # Navigation buttons
        prev_btn = QPushButton("◀")
        prev_btn.setFixedSize(24, 24)
        prev_btn.setStyleSheet("""
            QPushButton {
                background-color: #3c3c3c;
                color: #d4d4d4;
                border: 1px solid #555555;
                border-radius: 2px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
        """)
        prev_btn.clicked.connect(self.find_previous)
        find_layout.addWidget(prev_btn)
        
        next_btn = QPushButton("▶")
        next_btn.setFixedSize(24, 24)
        next_btn.setStyleSheet("""
            QPushButton {
                background-color: #3c3c3c;
                color: #d4d4d4;
                border: 1px solid #555555;
                border-radius: 2px;
                font-size: 10px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QPushButton:pressed {
                background-color: #2a2a2a;
            }
        """)
        next_btn.clicked.connect(self.find_next)
        find_layout.addWidget(next_btn)
        
        # Counter label (right) - shows position/total
        self.find_counter = QLabel("0/0")
        self.find_counter.setStyleSheet("color: #858585; font-size: 11px;")
        self.find_counter.setMinimumWidth(40)
        find_layout.addWidget(self.find_counter)
        
        # Close button (right)
        close_find_btn = QPushButton("✕")
        close_find_btn.setFixedSize(24, 24)
        close_find_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #858585;
                border: none;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #c42b1c;
                color: #ffffff;
                border-radius: 2px;
            }
        """)
        close_find_btn.clicked.connect(self.hide_find_widget)
        find_layout.addWidget(close_find_btn)
        
        self.find_widget.hide()  # Hidden by default - buttons only show when find is opened
        self.find_widget.setVisible(False)  # Extra ensure it's hidden
        
        self.mainlayout.addWidget(self.find_widget, 0)
        self.mainlayout.addWidget(main_container, 1)
        
        # Initialize terminal widget
        self.terminal_container = self.create_terminal_widget()
        self.splitter.addWidget(self.terminal_container)
        self.terminal_container.hide()  # Hidden by default
        
        self.make_json_file()
        self.check_no_file()
        self.auto_open_file_recent()
        self.auto_check_current_file_used()
        
        # Load extensions installed
        QTimer.singleShot(500, self.marketplace.load_all_contributions)
        QTimer.singleShot(900, self.check_value_file_path)

    def setProperty_tabfile_non_exist(self, index):
        widget = self.tabFile.widget(index)
        if widget and widget.property("non_exist") == False:
            self.tabFile.tabBar().setTabTextColor(index, QColor("#ffffff"))
            widget.setProperty("non_exist", None)
            return True
        return False

    def check_value_file_path(self):
        list_path_non_exist = []
        # loop số lượng tab trong tabFile
        for i in range(self.tabFile.count()):
            widget = self.tabFile.widget(i)
            #check widget có phải là none hay không
            if widget:
                #lấy giá trị "file_path" của widget được gắn cho editor
                path = widget.property("file_path")
                if path != "untitled" and path != None and Path(path).exists() == False:
                    list_path_non_exist.append(path)
        
        for path in list_path_non_exist:
            for i in range(self.tabFile.count()):
                widget = self.tabFile.widget(i)
                if widget:
                    if widget.property("file_path") == path:
                        self.tabFile.tabBar().setTabTextColor(i, QColor("#858585"))
                        widget.setProperty("non_exist", False)


    def create_editor(self, file_path=None, content=""):
        if file_path:
            ext = os.path.splitext(file_path)[1].lower()
            
            # --- 1. Xử lý các editor không phải code (Non-code editors như Image_editor,...) ---
            if self.is_non_code_file(ext):
                try:
                    editor = self.create_non_code_editor(file_path, ext)
                    if editor:
                        editor.setProperty("file_path", os.path.abspath(file_path))
                        return editor
                except NonCodeEditorError as e:
                    logger.error(f"Lỗi khởi tạo non-code editor cho '{file_path}': {e}")
                    QMessageBox.warning(self, "Lỗi mở file", str(e))
                    return None
                except Exception as e:
                    logger.error(f"Lỗi ngoại lệ khi tạo non-code editor cho '{file_path}': {e}")
                    QMessageBox.warning(self, "Lỗi", f"Không thể hiển thị file: {e}")
                    return None

            # --- 2. Chặn các file nhị phân/âm thanh chưa có editor hỗ trợ ---
            if self.check_non_lang_from_ext(ext):
                QMessageBox.information(
                    self, "Thông báo",
                    f"Định dạng '{ext}' hiện chưa được hỗ trợ trình xem phù hợp trong VNCode."
                )
                return None

        class LineNumberArea(QWidget):
            def __init__(self, editor):
                super().__init__(editor)
                self.editor = editor
                self.editor.blockCountChanged.connect(self.update_width)
                self.editor.updateRequest.connect(self.update_on_scroll)
                self.update_width()

            def sizeHint(self):
                return QSize(self.get_width(), 0)

            def get_width(self):
                digits = len(str(max(1, self.editor.document().blockCount())))
                space = 8 + self.editor.fontMetrics().horizontalAdvance('9') * digits
                return space

            def update_width(self, *args):
                width = self.get_width()
                self.editor.setViewportMargins(width, 0, 0, 0)

            def update_on_scroll(self, rect, scroll):
                if scroll:
                    self.scroll(0, scroll)
                else:
                    self.update(0, rect.y(), self.width(), rect.height())
                if rect.contains(self.editor.viewport().rect()):
                    self.update_width()

            def paintEvent(self, event):
                painter = QPainter(self)
                painter.fillRect(event.rect(), QColor("#1e1e1e"))

                block = self.editor.document().findBlock(self.editor.firstVisibleBlock().position())
                block_number = block.blockNumber()
                top = int(self.editor.blockBoundingGeometry(block).translated(self.editor.contentOffset()).top())
                bottom = top + int(self.editor.blockBoundingRect(block).height())

                while block.isValid() and top <= event.rect().bottom():
                    if block.isVisible() and bottom >= event.rect().top():
                        number = str(block_number + 1)
                        painter.setPen(QColor("#858585"))
                        painter.drawText(0, top, self.width() - 5, self.editor.fontMetrics().height(),
                                         Qt.AlignRight | Qt.AlignVCenter, number)
                    block = block.next()
                    top = bottom
                    bottom = top + int(self.editor.blockBoundingRect(block).height())
                    block_number += 1
        class CodeHighlighter(QSyntaxHighlighter):
            def __init__(self, parent=None, lang="", main=None):
                super().__init__(parent)
                self.lang = lang
                self.main = main  # Reference to Main instance for LSP queries
                self.highlighting_rules = []

                # Format for different types
                self.keyword_format = QTextCharFormat()
                self.keyword_format.setForeground(QColor("#569cd6"))  # Blue
                self.keyword_format.setFontWeight(QFont.Bold)

                self.function_format = QTextCharFormat()
                self.function_format.setForeground(QColor("#c586c0")) # Purple for functions

                self.class_format = QTextCharFormat()
                self.class_format.setForeground(QColor("#ffb86c")) # Orange for classes

                self.number_format = QTextCharFormat()
                self.number_format.setForeground(QColor("#b5cea8")) # Green for numbers

                self.string_format = QTextCharFormat()
                self.string_format.setForeground(QColor("#ce9178"))  # cam

                self.comment_format = QTextCharFormat()
                self.comment_format.setForeground(QColor("#6a9955"))  # Dark green for comments

                self.brace_format = QTextCharFormat()
                self.brace_format.setForeground(QColor("#ffd700"))  # Gold for brackets

                self.identifier_format = QTextCharFormat()
                self.identifier_format.setForeground(QColor("#ffffff"))  # White for identifiers

                # Variable Format (for Python - white)
                self.variable_format = QTextCharFormat()
                self.variable_format.setForeground(QColor("#ffffff"))  # White for variables

                self.escape_format = QTextCharFormat()
                self.escape_format.setForeground(QColor("#d7ba7d"))  # Dark yellow for escape sequences

                # String Prefix Format (f, r, b, u)
                self.string_prefix_format = QTextCharFormat()
                self.string_prefix_format.setForeground(QColor("#6a9955"))  # Dark green for string prefixes

                # F-String Specific Formats (from test.py)
                self.fstring_format = QTextCharFormat()
                self.fstring_format.setForeground(QColor("#2aa198"))  # Teal/Xanh lá for f-string

                self.fstring_brace_format = QTextCharFormat()
                self.fstring_brace_format.setForeground(QColor("#ce9178"))  # Red-orange for braces
                self.fstring_brace_format.setFontWeight(QFont.Bold)

                # Argument Highlight Format (Red-Orange)
                self.argument_format = QTextCharFormat()
                self.argument_format.setForeground(QColor("#ce9178"))  # Red-orange for arguments
                
                # Module Format
                self.module_format = QTextCharFormat()
                self.module_format.setForeground(QColor("#b5cea8"))  # Green for modules and #include

                # Unused Symbols Format (from test.py)
                self.unused_var_format = QTextCharFormat()
                self.unused_var_format.setForeground(QColor("#757575"))  # Gray-white for unused variables
                self.unused_var_format.setFontItalic(True)  # Italic để dễ phân biệt

                self.unused_func_format = QTextCharFormat()
                self.unused_func_format.setForeground(QColor("#8a7fa4"))  # Gray-purple for unused functions
                self.unused_func_format.setFontWeight(QFont.Bold)

                self.unused_class_format = QTextCharFormat()
                self.unused_class_format.setForeground(QColor("#b59a7a"))  # Gray-orange for unused classes
                self.unused_class_format.setFontWeight(QFont.Bold)

                # ========================================================
                if self.lang != "markdown":
                    # 0. C/C++ Macros (Highest priority: overrides keywords and identifiers)
                    if self.lang in ['cpp', 'c']:
                        self.highlighting_rules.append((re.compile(r'^\s*(#\s*[a-zA-Z0-9_]+)'), self.module_format, 1))
                        self.highlighting_rules.append((re.compile(r'#\s*include\s*(<[^>]+>)'), self.string_format, 1))

                    # 1. Numbers (first)
                    self.highlighting_rules.append((re.compile(r'\b\d+(\.\d+)?\b'), self.number_format))
                
                    # 2. Keywords (will override identifiers)
                    keywords = [
                        'if', 'else', 'for', 'while', 'do', 'switch', 'case', 'return', 'class', 'struct',
                        'int', 'float', 'double', 'char', 'void', 'bool', 'const', 'static', 'public', 'private',
                        'def', 'import', 'from', 'as', 'True', 'False', 'None', 'print', 'in', 'elif', 'try', 'except', 
                        'finally', 'with', 'yield', 'async', 'await', 'lambda', 'pass', 'break', 'continue'
                    ]
                    for word in keywords:
                        pattern = r'\b' + word + r'\b'
                        self.highlighting_rules.append((re.compile(pattern), self.keyword_format))

                    # 3. Braces
                    self.highlighting_rules.append((re.compile(r'[\{\}\[\]\(\)]'), self.brace_format))

                    # 4. String Prefix (f, r, b, u)
                    self.highlighting_rules.append((re.compile(r'\b[fFrRbBuU]+(?=["\'])'), self.string_prefix_format))

                    # 5. Strings
                    self.highlighting_rules.append((re.compile(r'"[^"\\]*(\\.[^"\\]*)*"'), self.string_format))
                    self.highlighting_rules.append((re.compile(r"'[^'\\]*(\\.[^'\\]*)*'"), self.string_format))

                    # 6. F-String (only Python)
                    if self.lang in ['python', 'nim']:
                        self.fstring_pattern = re.compile(
                            r'([fF]"[^"\n]*)?(\{[^"\n]*?\})?([^"\n]*?")'
                        )
                        self.highlighting_rules.append((self.fstring_pattern, "fstring-enhanced"))
                    
                    self.highlighting_rules.append((re.compile(r'f"[^"\\]*(\\.[^"\\]*)*"', re.IGNORECASE), self.fstring_format))
                    self.highlighting_rules.append((re.compile(r"f'[^'\\]*(\\.[^'\\]*)*'", re.IGNORECASE), self.fstring_format))

                    # 7. Escape sequences
                    self.highlighting_rules.append((re.compile(r'\\[\\\'"nrtvfa0-7xUu]'), self.escape_format))

                    # 8. PEP8-based identifier highlighting (ONLY FOR PYTHON)
                    if self.lang == 'python':
                        # Modules in import/from
                        self.highlighting_rules.append((re.compile(r'\b(?:import|from)\s+([a-zA-Z0-9_\.]+)'), self.module_format, 1))

                        # Functions (followed by '(')
                        self.highlighting_rules.append((re.compile(r'\b[a-zA-Z_][a-zA-Z0-9_]*(?=\s*\()'), self.function_format))
                        
                        # Classes (CapWords - starts with uppercase)
                        self.highlighting_rules.append((re.compile(r'\b[A-Z][a-zA-Z0-9_]*\b'), self.class_format))
                        
                        # Variables (starts with lowercase or _)
                        self.highlighting_rules.append((re.compile(r'\b[a-z_][a-zA-Z0-9_]*\b'), self.variable_format))
                    else:
                        # For other languages, use simpler rules
                        # Functions (followed by '(')
                        self.highlighting_rules.append((re.compile(r'\b[a-zA-Z_][a-zA-Z0-9_]*(?=\s*\()'), self.function_format))
                        
                        # Classes (CapWords)
                        self.highlighting_rules.append((re.compile(r'\b[A-Z][a-zA-Z0-9_]*\b'), self.class_format))

                    # 9. Arguments (only Python)
                    if self.lang in ['python', 'nim']:
                        self.argument_pattern = re.compile(r'\([^()]*\)')
                        self.highlighting_rules.append((self.argument_pattern, "argument"))

                    # 10. Generic identifiers (fallback for all languages)
                    self.highlighting_rules.append((re.compile(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b'), self.identifier_format))

                    # 11. Comments
                    self.highlighting_rules.append((re.compile(r'//.*'), self.comment_format))
                    self.highlighting_rules.append((re.compile(r'/\*.*?\*/', re.DOTALL), self.comment_format))
                    if self.lang in ['python', 'nim', 'yaml', 'sh', 'bash', 'rb']:
                        self.highlighting_rules.append((re.compile(r'#.*'), self.comment_format))
                else:
                    # Markdown syntax highlighting
                    header_format = QTextCharFormat()
                    header_format.setForeground(QColor("#58a6ff")) # GitHub Blue
                    header_format.setFontWeight(QFont.Bold)
                    self.highlighting_rules.append((QRegularExpression(r"^#{1,6}\s+.*"), header_format))

                    bold_format = QTextCharFormat()
                    bold_format.setFontWeight(QFont.Bold)
                    bold_format.setForeground(QColor("#d2a8ff"))
                    self.highlighting_rules.append((QRegularExpression(r"\*\*[^*]+?\*\*|__[^_]+?__"), bold_format))

                    italic_format = QTextCharFormat()
                    italic_format.setFontItalic(True)
                    italic_format.setForeground(QColor("#e5c07b"))
                    self.highlighting_rules.append((QRegularExpression(r"(?<!\*)\*[^* \t\n][^*]*\*(?!\*)|(?<!_)_[^_ \t\n][^_]*_(?!_)"), italic_format))

                    code_format = QTextCharFormat()
                    code_format.setForeground(QColor("#f0883e")) # Orange
                    code_format.setFontFamily("Consolas")
                    self.highlighting_rules.append((QRegularExpression(r"`[^`]+`"), code_format))

                    codeblock_format = QTextCharFormat()
                    codeblock_format.setForeground(QColor("#f0883e"))
                    codeblock_format.setFontWeight(QFont.Bold)
                    self.highlighting_rules.append((QRegularExpression(r"^```.*"), codeblock_format))

                    link_format = QTextCharFormat()
                    link_format.setForeground(QColor("#7ee787")) # Green
                    self.highlighting_rules.append((QRegularExpression(r"\[.*?\]\(.*?\)"), link_format))

                    quote_format = QTextCharFormat()
                    quote_format.setForeground(QColor("#8b949e")) # Grey
                    quote_format.setFontItalic(True)
                    self.highlighting_rules.append((QRegularExpression(r"^>.*"), quote_format))

                    list_format = QTextCharFormat()
                    list_format.setForeground(QColor("#79c0ff"))
                    list_format.setFontWeight(QFont.Bold)
                    self.highlighting_rules.append((QRegularExpression(r"^\s*([-*+]|\d+\.)\s+"), list_format))

                    hr_format = QTextCharFormat()
                    hr_format.setForeground(QColor("#484f58"))
                    hr_format.setFontWeight(QFont.Bold)
                    self.highlighting_rules.append((QRegularExpression(r"^(\*{3,}|-{3,}|_{3,})\s*$"), hr_format))
                
                # TRY TO APPLY EXTENSION HIGHLIGHTER
                # Access main window's extension hooks
                try:
                    from api import get_syntax_highlighter_for_language, load_textmate_grammar, apply_textmate_grammar_to_highlighter
                    # This will be set by main window later
                    self.extension_hooks_ref = None
                except Exception as e:
                    logger.debug(f"Extension highlighter not available: {e}")
                
                # Caching + Debounce for unused symbols analysis
                self.unused_symbols_cache = []  # Cache results từ lần phân tích cuối
                self.last_document_hash = None  # Hash của document lần cuối để detect thay đổi
                
                # LSP semantic cache - stores symbol classification (func/class/var)
                self.lsp_symbols_cache = {}  # LSP classification from get_buffer_symbols
                
                self.debounce_timer = QTimer()  # Timer cho debouncing
                self.debounce_timer.setSingleShot(True)  # Chỉ fire một lần
                self.debounce_timer.timeout.connect(self.on_document_changed)
                self.debounce_delay = 500  # milliseconds - chỉ phân tích sau khi ngừng gõ 0.5s
                
                if self.document():
                    self.document().contentsChange.connect(lambda: self.debounce_timer.start(self.debounce_delay))
                QTimer.singleShot(100, self.on_document_changed)
            
            def analyze_unused_symbols(self, text):
                """
                Hàm phân tích AST chuẩn hóa tọa độ, triệt tiêu lỗi lệch dòng Windows (\r\n)
                """
                highlights = []
                if not text or not text.strip():
                    return highlights
        
                # CHUẨN HÓA QUAN TRỌNG: Ép toàn bộ dấu xuống dòng về \n để khớp hoàn toàn với PyQt
                text = text.replace('\r\n', '\n').replace('\r', '\n')
    
                try:
                    tree = ast.parse(text)
                except Exception:
                    # Nếu đang gõ dở bị lỗi cú pháp, trả về rỗng để giữ nguyên màu cũ, tránh crash IDE
                    return highlights

                # Đếm số lần xuất hiện toàn cục của các từ định danh
                all_names = []
                for node in ast.walk(tree):
                    if isinstance(node, ast.Name):
                        all_names.append(node.id)
                    elif isinstance(node, ast.Attribute):
                        all_names.append(node.attr)

                name_counts = Counter(all_names)

                # Duyệt cây AST để lấy vị trí chính xác (Dòng và Cột gốc)
                for node in ast.walk(tree):
                    # 1. Kiểm tra Hàm / Method chưa dùng
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        if name_counts[node.name] <= 1:
                            length = len(node.name)
                            # Tính từ vị trí node bắt đầu, bỏ qua chữ 'def ' (4 ký tự) để trỏ thẳng vào tên hàm
                            start_col = node.col_offset + 4
                            highlights.append((node.lineno, start_col, length, self.unused_func_format))

                    # 2. Kiểm tra Class / Struct chưa dùng
                    elif isinstance(node, ast.ClassDef):
                        if name_counts[node.name] <= 1:
                            length = len(node.name)
                            # Bỏ qua chữ 'class ' (6 ký tự) để trỏ thẳng vào tên class
                            start_col = node.col_offset + 6
                            highlights.append((node.lineno, start_col, length, self.unused_class_format))

                    # 3. Kiểm tra Biến số gán thông thường (=)
                    elif isinstance(node, ast.Assign):
                        for target in node.targets:
                            if isinstance(target, ast.Name) and name_counts[target.id] <= 1:
                                highlights.append((target.lineno, target.col_offset, len(target.id), self.unused_var_format))
                            elif isinstance(target, ast.Attribute) and name_counts[target.attr] <= 1:
                                highlights.append((target.lineno, target.col_offset, len(target.attr), self.unused_var_format))

                    # 4. Kiểm tra Biến số dạng Type Hint (ví dụ: x: int = 5)
                    elif isinstance(node, ast.AnnAssign):
                        if isinstance(node.target, ast.Name) and name_counts[node.target.id] <= 1:
                            target = node.target
                            highlights.append((target.lineno, target.col_offset, len(target.id), self.unused_var_format))

                return highlights
            
            def on_document_changed(self):
                """Called by debounce timer - analyze unused symbols with caching."""
                if self.lang != 'python':
                    return
                
                doc_text = self.document().toPlainText()
                
                # Calculate hash of current document
                doc_hash = hashlib.md5(doc_text.encode()).hexdigest()
                
                # Only analyze if document content changed
                if doc_hash != self.last_document_hash:
                    self.last_document_hash = doc_hash
                    self.unused_symbols_cache = self.analyze_unused_symbols(doc_text)
                    # Trigger full document rehighlight
                    self.rehighlight()

            def apply_extension_highlighter(self, extension_hooks):
                """Apply syntax highlighting rules from extension grammar if available."""
                if not extension_hooks or not self.lang:
                    return
                
                try:
                    from api import get_syntax_highlighter_for_language, load_textmate_grammar, apply_textmate_grammar_to_highlighter
                    
                    highlighter_ext = get_syntax_highlighter_for_language(self.lang, extension_hooks)
                    if highlighter_ext:
                        logger.info(f"Applying highlighter extension for {self.lang}")
                        contributions = highlighter_ext.get("contributions", {})
                        grammars = contributions.get("grammars", [])
                        
                        if grammars:
                            # Load first grammar
                            grammar_info = grammars[0]
                            grammar_path = grammar_info.get("path", "")
                            
                            if grammar_path:
                                grammar = load_textmate_grammar(grammar_path)
                                if grammar:
                                    apply_textmate_grammar_to_highlighter(self, grammar, self.lang)
                except Exception as e:
                    logger.debug(f"Failed to apply extension highlighter: {e}")

            def highlightBlock(self, text):
                if self.lang in ("txt", "plaintext"):
                    return

                if self.lang == "markdown":
                    for pattern, format_style in self.highlighting_rules:
                        match_iterator = pattern.globalMatch(text)
                        while match_iterator.hasNext():
                            match = match_iterator.next()
                            self.setFormat(match.capturedStart(), match.capturedLength(), format_style)
                    return
                
                # 1. Apply generic syntax highlighting rules
                for rule in reversed(self.highlighting_rules):
                    pattern = rule[0]
                    fmt = rule[1]
                    group = rule[2] if len(rule) > 2 else 0

                    if isinstance(fmt, str):
                        if fmt == "argument":
                            for match in pattern.finditer(text):
                                for word_match in re.finditer(r'\b[a-zA-Z_]\w*\b', match.group()):
                                    self.setFormat(match.start() + word_match.start(), word_match.end() - word_match.start(), self.argument_format)
                        elif fmt == "fstring-enhanced":
                            for match in pattern.finditer(text):
                                if match.group(1):
                                    self.setFormat(match.start(1), match.end(1) - match.start(1), self.fstring_format)
                                if match.group(2):
                                    self.setFormat(match.start(2), match.end(2) - match.start(2), self.fstring_brace_format)
                                if match.group(3):
                                    self.setFormat(match.start(3), match.end(3) - match.start(3), self.fstring_format)
                        continue

                    for match in pattern.finditer(text):
                        self.setFormat(match.start(group), match.end(group) - match.start(group), fmt)

                # 3. Apply custom overrides for CapWords variables and dotted access
                line_strip = text.strip()
                is_import_or_include = (
                    line_strip.startswith('import ') or 
                    line_strip.startswith('from ') or 
                    line_strip.startswith('namespace') or 
                    line_strip.startswith('using ') or
                    line_strip.startswith('#include') or
                    line_strip.startswith('#define')
                )

                if not is_import_or_include:
                    # PASS A: Dotted access overrides (e.g., obj.MyClass.member)
                    dotted_pattern = re.compile(r'\b([a-zA-Z_]\w*(?:\s*\.\s*[a-zA-Z_]\w*)+)\b')
                    for match in dotted_pattern.finditer(text):
                        dotted_path = match.group(1)
                        path_start = match.start(1)
                        path_end = match.end(1)
                        
                        # Find the last identifier in the dotted path
                        last_matches = list(re.finditer(r'\b[a-zA-Z_]\w*\b', dotted_path))
                        if last_matches:
                            last_match = last_matches[-1]
                            last_word = last_match.group()
                            last_start = path_start + last_match.start()
                            last_len = len(last_word)
                            
                            after_text = text[path_end:].lstrip()
                            is_func = after_text.startswith('(')
                            is_var = after_text.startswith('=')
                            
                            if is_func:
                                # Only format the last identifier as a function
                                self.setFormat(last_start, last_len, self.function_format)
                                # Clear formatting for preceding elements in the path
                                self.setFormat(path_start, last_start - path_start, self.variable_format)
                            elif is_var:
                                # Only format the last identifier as a variable
                                self.setFormat(last_start, last_len, self.variable_format)
                                # Clear formatting for preceding elements
                                self.setFormat(path_start, last_start - path_start, self.variable_format)
                            else:
                                # Clear formatting for the entire dotted path
                                self.setFormat(path_start, path_end - path_start, self.variable_format)

                    # PASS B: CapWords Variable Overrides (starts with uppercase)
                    capwords_pattern = re.compile(r'\b([A-Z][a-zA-Z0-9_]*)\b')
                    for match in capwords_pattern.finditer(text):
                        word = match.group(1)
                        start = match.start(1)
                        end = match.end(1)
                        
                        # A Class call like MyClass() is NOT a variable, so don't override
                        if text[end:].lstrip().startswith('('):
                            continue
                            
                        is_var_context = False
                        
                        # Condition 1: Preceded or followed by = (Python assignment syntax)
                        preceding_text = text[:start]
                        has_eq_before = '=' in preceding_text
                        has_eq_after = text[end:].lstrip().startswith('=')
                        
                        if has_eq_before or has_eq_after:
                            is_var_context = True
                            
                        # Condition 2: Preceded by a C/C++ data type or another type identifier
                        if not is_var_context:
                            match_prev = re.search(r'\b([a-zA-Z_]\w*)\s+$', preceding_text)
                            if match_prev:
                                prev_word = match_prev.group(1)
                                type_keywords = {
                                    'int', 'float', 'double', 'char', 'bool', 'void', 
                                    'short', 'long', 'unsigned', 'signed', 'const', 'static'
                                }
                                definition_blacklist = {
                                    'class', 'struct', 'def', 'import', 'from', 'return', 
                                    'new', 'delete', 'and', 'or', 'not', 'in', 'is', 'as', 
                                    'lambda', 'yield', 'pass', 'except', 'raise'
                                }
                                # If preceded by a C type, or another identifier that is not in the blacklist
                                if (prev_word in type_keywords or 
                                    (prev_word[0].isupper() and prev_word not in definition_blacklist) or
                                    (prev_word not in definition_blacklist)):
                                    is_var_context = True
                                    
                        if is_var_context:
                            self.setFormat(start, end - start, self.variable_format)

                # 2. Apply unused symbols from AST
                current_line_num = self.currentBlock().blockNumber() + 1
                for item_line, start_col, length, fmt in self.unused_symbols_cache:
                    if item_line == current_line_num:
                        if start_col >= 0 and (start_col + length) <= len(text):
                            self.setFormat(start_col, length, fmt)
        class CustomEditor(QPlainTextEdit):
            def __init__(self, parent=None):
                super().__init__(parent)
                self.setFont(QFont("Consolas", 11))
                self.setTabStopDistance(QFontMetricsF(self.font()).horizontalAdvance(' ') * 4)
                self.completer = None
                self.init_completer()
                self.auto_pairs = {
                    '"': '"',
                    "'": "'",
                    "(": ")",
                    "[": "]",
                    "{": "}",
                }

            def resizeEvent(self, event):
                super().resizeEvent(event)
                if hasattr(self, 'line_number_area') and self.line_number_area is not None:
                    cr = self.contentsRect()
                    self.line_number_area.setGeometry(QRect(cr.left(), cr.top(), self.line_number_area.get_width(), cr.height()))

            def init_completer(self):
                self.completer = QCompleter(self)
                self.completer.setCaseSensitivity(Qt.CaseInsensitive)
                self.completer.setFilterMode(Qt.MatchStartsWith)
                self.completer.setCompletionMode(QCompleter.PopupCompletion)
                self.completer.setModelSorting(QCompleter.CaseInsensitivelySortedModel)
                self.completer.setWidget(self)
                self.completer.activated.connect(self.insert_completion)

                popup = self.completer.popup()
                popup.setStyleSheet("""
                    QAbstractItemView {
                        background-color: #252526;
                        color: #d4d4d4;
                        selection-background-color: #094771;
                        selection-color: white;
                        border: 1px solid #007acc;
                        min-width: 220px;
                        font-family: Consolas;
                        font-size: 13px;
                    }
                """)

            def text_under_cursor(self):
                tc = self.textCursor()
                tc.select(tc.WordUnderCursor)
                return tc.selectedText()
            
            def insert_completion(self, completion):
                popup = self.completer.popup()
                index = popup.currentIndex()
                real_name = index.data(Qt.UserRole)

                if not real_name:
                    real_name = completion.split(' ')[0]

                tc = self.textCursor()
                tc.movePosition(tc.MoveOperation.Left, tc.MoveMode.MoveAnchor, len(self.completer.completionPrefix() or ""))
                tc.select(tc.WordUnderCursor)
                tc.removeSelectedText()
                tc.insertText(real_name)
                self.setTextCursor(tc)

                if popup.isVisible():
                    popup.hide()

            def keyPressEvent(self, event):
                key = event.text()
                key_code = event.key()

                if key in self.auto_pairs:
                    tc = self.textCursor()
                    tc.insertText(key + self.auto_pairs[key])
                    tc.movePosition(tc.MoveOperation.Left, tc.MoveMode.MoveAnchor, 1)  
                    self.setTextCursor(tc)
                    QTimer.singleShot(50, self.trigger_completion)
                    event.accept()
                    return

                if key in self.auto_pairs.values():
                    tc = self.textCursor()
                    next_char = self.toPlainText()[tc.position():tc.position()+1]
                    if next_char == key:
                        tc.movePosition(tc.MoveOperation.Right, tc.MoveMode.MoveAnchor, 1)
                        self.setTextCursor(tc)
                        event.accept()
                        return

                if self.completer and self.completer.popup().isVisible():
                    if key_code in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Tab):
                        index = self.completer.popup().currentIndex()
                        if index.isValid():
                            self.insert_completion(index.data(Qt.DisplayRole))
                        else:
                            self.insert_completion(self.completer.currentCompletion())
                        event.accept()
                        return
                    if key_code == Qt.Key_Escape:
                        self.completer.popup().hide()
                        event.accept()
                        return
                    if key_code in (Qt.Key_Up, Qt.Key_Down):
                        super().keyPressEvent(event)
                        return

                # --- Lorem expansion: gõ "lorem" rồi Tab → sinh lorem ipsum ---
                if key_code == Qt.Key_Tab:
                    word = self.text_under_cursor().strip()
                    if word.lower() == "lorem":
                        global _lorem_cache
                        tc = self.textCursor()
                        tc.select(tc.WordUnderCursor)
                        tc.removeSelectedText()
                        tc.insertText(_lorem_cache)          # dùng cache → tức thì, 0ms
                        self.setTextCursor(tc)
                        event.accept()
                        QTimer.singleShot(0, _refresh_lorem_cache)  # refresh ngay sau khi insert
                        return

                if key_code in (Qt.Key_Return, Qt.Key_Enter):
                    tc = self.textCursor()
                    current_line = tc.block().text()
                    prefix_text = current_line[:tc.positionInBlock()]
                    
                    if prefix_text.strip():
                        indent = len(current_line) - len(current_line.lstrip())
                        indent_str = current_line[:indent]
                        
                        last_char = prefix_text.strip()[-1]
                        
                        ext = os.path.splitext(self.property("file_path") or "")[1].lower()
                        lang = self.window()._get_lang_from_ext(ext)
                        
                        if lang in ['python', 'nim'] and last_char == ':':
                            super().keyPressEvent(event)
                            self.insertPlainText(indent_str + "    ")
                            return
                            
                        elif lang in ['cpp', 'c', 'java', 'js', 'javascript', 'csharp', 'php'] and last_char == '{':
                            super().keyPressEvent(event)
                            self.insertPlainText(indent_str + "    ")
                            
                            full_text_after = self.toPlainText()[tc.position():]
                            if '}' not in full_text_after.split('\n')[0]: 
                                tc2 = self.textCursor()
                                pos_before_close = tc2.position()
                                self.insertPlainText("\n" + indent_str + "}")
                                tc2.setPosition(pos_before_close)
                                self.setTextCursor(tc2)
                            return
                        
                        else:
                            super().keyPressEvent(event)
                            self.insertPlainText(indent_str)
                            return
                    else:
                        super().keyPressEvent(event)
                        return

                super().keyPressEvent(event)

                ext = os.path.splitext(self.property("file_path") or "")[1].lower()
                if ext == ".txt":
                    if self.completer.popup().isVisible():
                        self.completer.popup().hide()
                    return

                lang = self.window()._get_lang_from_ext(ext)
                if lang in ["cpp", "c"]:
                    trigger_chars = ['"', "'", '(', '[', '{', '<', '.', '_', ' ', ':', '-', '=']
                else:
                    trigger_chars = ['"', "'", '(', '[', '{', '<', '.', '_', ' ', '-', '=']
                if event.text() in trigger_chars or event.text().isalnum() or key_code == Qt.Key_Backspace:
                    QTimer.singleShot(50, self.trigger_completion)

            def trigger_completion(self):
                ext = os.path.splitext(self.property("file_path") or "")[1].lower()
                if ext == ".txt":
                    if self.completer.popup().isVisible():
                        self.completer.popup().hide()
                    return

                prefix = self.text_under_cursor().strip()
                lang = self.window()._get_lang_from_ext(ext)
                
                if not prefix and self.toPlainText():
                    tc = self.textCursor()
                    if tc.position() > 0:
                        prev_char = self.toPlainText()[tc.position()-1]
                        if prev_char not in ['(', '[', '{', '<', ' ', '.', ':', '=']:
                            if self.completer.popup().isVisible():
                                self.completer.popup().hide()
                            return
                        if lang in ["cpp", "c"]:
                            if prev_char not in ['(', '[', '{', '<', ' ', '.', '=']:
                                if self.completer.popup().isVisible():
                                    self.completer.popup().hide()
                                return
                            
                elif not prefix:
                    if self.completer.popup().isVisible():
                        self.completer.popup().hide()
                    return

                cursor = self.textCursor()
                cursor_pos = cursor.position()
                full_text = self.toPlainText()
                
                ext = os.path.splitext(self.property("file_path") or "")[1].lower()
                lang = self.window()._get_lang_from_ext(ext)

                suggestions = self.window().get_buffer_symbols(full_text, cursor_pos, prefix, lang)

                if suggestions:
                    model = QStandardItemModel(self)
                    for real_name, display in suggestions:
                        item = QStandardItem(display)
                        item.setData(real_name, Qt.UserRole)  
                        model.appendRow(item)

                    self.completer.setModel(model)
                    self.completer.setCompletionPrefix(prefix)

                    rect = self.cursorRect()
                    rect.translate(0, self.fontMetrics().height() + 4)
                    rect.setWidth(250)

                    self.completer.complete(rect)
                    popup = self.completer.popup()
                    popup.raise_()
                    popup.activateWindow()
                    popup.show()
                else:
                    if self.completer.popup().isVisible():
                        self.completer.popup().hide()
        ext = os.path.splitext(file_path)[1].lower() if file_path else ""
        editor = CustomEditor()
        editor.setPlainText(content)
        if file_path:
            editor.setProperty("file_path", os.path.abspath(file_path))

        editor.line_number_area = LineNumberArea(editor)

        lang = self._get_lang_from_ext(ext)
        if ext == ".txt":
            # Fallback: không highlight hay suggest syntax đối với file .txt
            editor.highlighter = None
        else:
            editor.highlighter = CodeHighlighter(editor.document(), lang)
            
            # Apply extension highlighter if available
            if hasattr(self, 'extension_hooks') and self.extension_hooks:
                try:
                    editor.highlighter.apply_extension_highlighter(self.extension_hooks)
                except Exception as e:
                    logger.debug(f"Failed to apply extension highlighter: {e}")

        if ext == ".md":
            widget = MarkDownEditor(editor=editor, filename=os.path.abspath(file_path) if file_path else None)
            if file_path:
                widget.setProperty("file_path", os.path.abspath(file_path))
            
            widget.textChanged.connect(self.on_editor_text_changed)
            widget.textChanged.connect(lambda: self.auto_save_specific_editor(widget))
            widget.textChanged.connect(self.on_text_changed_for_syntax)
            widget.cursorPositionChanged.connect(self.on_cursor_activity)
            widget.cursorPositionChanged.connect(self.update_cursor_position)
            return widget
        else:
            editor.textChanged.connect(self.on_editor_text_changed)
            editor.textChanged.connect(lambda: self.auto_save_specific_editor(editor))
            editor.textChanged.connect(self.on_text_changed_for_syntax)
            editor.cursorPositionChanged.connect(self.on_cursor_activity)
            editor.cursorPositionChanged.connect(self.update_cursor_position)
            return editor
    def on_tab_changed(self, index):
        if index >= 0:
            self.editor = self.tabFile.widget(index)
            self.current_file = self.editor.property("file_path") if self.editor else None
            if self.editor and hasattr(self.editor, 'toPlainText'):
                self.last_current_text = self.editor.toPlainText()
                if self.syntax_timer:
                    self.syntax_timer.start(100)
            else:
                self.last_current_text = ""
                if self.syntax_view:
                    self.syntax_view.clear()
                    self.syntax_view.hide()
        else:
            self.editor = None
            self.current_file = None
            if self.syntax_view:
                self.syntax_view.clear()
                self.syntax_view.hide()
        self.update_cursor_position()
        
        # Cập nhật trạng thái cho action Recovery Hex (chỉ bật khi tab hiện tại là file binary)
        if hasattr(self, 'recovery_hex_action'):
            editor = self.tabFile.widget(index) if index >= 0 else None
            is_bin = bool(editor and getattr(editor, 'is_binary', False) and hasattr(editor, 'recovery_from_blk'))
            self.recovery_hex_action.setEnabled(is_bin)

    def recovery_hex(self):
        """Khôi phục nội dung file nhị phân từ file .blk cùng tên trong thư mục blank"""
        editor = self.tabFile.currentWidget()
        if editor and getattr(editor, 'is_binary', False) and hasattr(editor, 'recovery_from_blk'):
            editor.recovery_from_blk()
        
    def _load_config(self):
        path_json = get_json_path()
        config = {"file_used": {}, "theme_color": self.theme_color, "web_browser": getattr(self, "web_browser", "auto"), "header_markdown": getattr(self, "header_markdown", DEFAULT_MARKDOWN_HEADER)}
        
        # Migrate old config from project directory if it exists
        old_config_path = Path(__file__).resolve().parent / "config_VNCode.json"
        if old_config_path.exists() and not path_json.exists():
            try:
                logger.info(f"Migrating config from {old_config_path} to {path_json}")
                import shutil
                shutil.copy2(old_config_path, path_json)
                old_config_path.unlink()  # Delete old file after migration
            except Exception as e:
                logger.error(f"Config migration error: {e}")
        
        if not path_json.exists() or path_json.stat().st_size == 0:
            return config
        try:
            with open(path_json, "r", encoding='utf-8') as f:
                data = json.load(f)
                if isinstance(data, dict):
                    config.update(data)
                    if "file_used" not in config or config["file_used"] is None:
                        config["file_used"] = {}
                return config
        except (json.JSONDecodeError, Exception) as e:
            logger.error(f"Config load error: {e}")
            return config

    def _save_config(self, config):
        try:
            path_json = get_json_path()
            # Ensure directory exists
            path_json.parent.mkdir(parents=True, exist_ok=True)
            with open(path_json, "w", encoding='utf-8') as f:
                json.dump(config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Config save error: {e}")

    def make_json_file(self):
        config = self._load_config()
        if "file_used" not in config:
            config["file_used"] = {}
        if "theme_color" in config:
            self.theme_color = config["theme_color"]
        else:
            config["theme_color"] = self.theme_color
        if "web_browser" in config:
            self.web_browser = config["web_browser"]
        else:
            config["web_browser"] = getattr(self, "web_browser", "auto")
        config.pop("language", None)
        self.setStyleSheet(self.styleSheet().replace("#1e1e1e", self.theme_color))
        self._save_config(config)

    

    
    

    def rename_file(self):
        idx = self.tabFile.currentIndex()
        if idx < 0:
            QMessageBox.warning(self, "Lỗi", "Chưa có tab nào để đổi tên.")
            return

        editor = self.tabFile.widget(idx)
        old_path = editor.property("file_path")
        
        if not old_path or not os.path.exists(old_path):
            QMessageBox.warning(self, "Lỗi", "Chỉ có thể đổi tên file đã được lưu trên đĩa.")
            return

        rename_dialog = RenameDialog(self)
        rename_dialog.line_edit.setText(os.path.basename(old_path))
        
        if rename_dialog.exec_() == QDialog.Accepted:
            new_name = rename_dialog.get_new_name()
            if not new_name:
                return
            
            old_dir = os.path.dirname(old_path)
            new_path = os.path.join(old_dir, new_name)
            
            if os.path.exists(new_path):
                QMessageBox.warning(self, "Lỗi", "Tên file đã tồn tại.")
                return
            
            try:
                os.rename(old_path, new_path)
                
                editor.setProperty("file_path", new_path)
                self.tabFile.setTabText(idx, new_name)
                self.adjust_tab_width(idx)
                self.set_tab_icon(idx, new_path)
                
                config = self._load_config()
                if old_path in config.get("file_used", {}):
                    del config["file_used"][old_path]
                config["file_used"][new_path] = new_name
                self._save_config(config)
                
                QMessageBox.information(self, "Thành công", f"Đã đổi tên file thành {new_name}")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể đổi tên file: {str(e)}")

    def toggle_auto_save(self, checked):
        self.auto_save_enabled = checked
        config = self._load_config()
        config["auto_save"] = checked
        self._save_config(config)
        logger.info(f"Auto-save is now {'ON' if checked else 'OFF'}")

    def about_app(self):
        text = "VNCode IDE\nPhiên bản 1.1\nTác giả: Nguyễn Trường Lâm\nEmail: nguyenvannghia1952tg@gmail.com\nteam: VNCore Lab"
        QMessageBox.information(self, "About VNCode", text)

    def find_file_path(self, file_name):
        search_dir = os.path.dirname(os.path.abspath(__file__))
        for root, dirs, files in os.walk(search_dir):
            for f in files:
                if f == file_name:
                    return os.path.join(root, f)
        return None

    def on_editor_text_changed(self):
        """Triggered mỗi khi bất kỳ editor nào thay đổi nội dung"""
        if self.auto_save_enabled:
            # Save immediately as requested by user
            self.auto_save_trigger()

    def auto_save_trigger(self):
        """Thực thi việc save tự động"""
        editor = self.tabFile.currentWidget()
        if editor:
            self.auto_save_specific_editor(editor)

    def auto_save_specific_editor(self, editor):
        if getattr(editor, 'is_binary', False) or not hasattr(editor, 'toPlainText'):
            if hasattr(editor, 'save_binary_file'):
                editor.save_binary_file()
            return
        file_path = editor.property("file_path")
        if not file_path or not os.path.exists(file_path):
            return
            
        text = editor.toPlainText()
        try:
            # Only save if there are actual changes (optional, save anyway for safety)
            with open(file_path, "w", encoding='utf-8') as f:
                f.write(text)
        
        except Exception as e:
            logger.error(f"Auto-save error: {e}")

    def on_cursor_activity(self):
        if self.syntax_view:
            self.syntax_view.hide()

    def on_text_changed_for_syntax(self):
        if self.syntax_view:
            self.syntax_view.hide()
        editor = self.tabFile.currentWidget() if hasattr(self, 'tabFile') else None
        if editor:
            fp = editor.property("file_path") or ""
            if os.path.splitext(str(fp))[1].lower() == ".txt":
                return
        if self.syntax_timer:
            self.syntax_timer.start(1000)

    def update_syntax_panel(self):
        if not self.syntax_view:
            return
        editor = self.tabFile.currentWidget()
        if not editor or not hasattr(editor, 'textCursor') or editor.textCursor() is None:
            self.syntax_view.clear()
            self.syntax_view.hide()
            return
        file_path = editor.property("file_path")
        lang = None
        if file_path:
            ext = os.path.splitext(str(file_path))[1].lower()
            lang = self.ext_to_lang.get(ext)
        if not lang:
            self.syntax_view.clear()
            self.syntax_view.hide()
            return
        info = SYNTAX_INFO.get(lang, "")
        if not info:
            self.syntax_view.clear()
            self.syntax_view.hide()
            return

        # Get current word at cursor position
        cursor = editor.textCursor()
        cursor.select(QTextCursor.WordUnderCursor)
        current_word = cursor.selectedText().strip()

        # Filter keywords
        parts = info.split(",")
        keywords = [p.strip() for p in parts if p.strip()]

        if current_word:
            filtered = [k for k in keywords if current_word.lower() in k.lower()]
        else:
            filtered = keywords

        self.syntax_view.clear()
        if current_word:
            self.syntax_view.addItem(f"\U0001f50d Tìm: '{current_word}' — Ngôn ngữ: {lang}")
        else:
            self.syntax_view.addItem(f"Ngôn ngữ: {lang}")

        if filtered:
            for k in filtered:
                self.syntax_view.addItem(k)
        else:
            self.syntax_view.addItem("(Không tìm thấy cú pháp phù hợp)")

        self.syntax_view.show()

    def insert_syntax_from_list(self, item):
        text = item.text()
        if text.startswith("Ngôn ngữ:") or text.startswith("\U0001f50d") or text.startswith("(Không tìm"):
            return
        editor = self.tabFile.currentWidget()
        if not editor:
            return
        cursor = editor.textCursor()
        if not text.endswith(" "):
            text = text + " "
        cursor.insertText(text)
        editor.setTextCursor(cursor)


    def close_tab(self, index):
        editor = self.tabFile.widget(index)
        file_path = editor.property("file_path") if editor else None
        if editor and hasattr(editor, "stop_sound"):
            try:
                editor.stop_sound()
            except Exception:
                pass
        
        self.tabFile.removeTab(index)
        
        if file_path:
            config = self._load_config()
            abs_path = os.path.abspath(file_path)
            if abs_path in config.get("file_used", {}):
                del config["file_used"][abs_path]
                self._save_config(config)
        
        self.check_no_file()

    def get_file_icon(self, file_path):
        """Get language icon for file based on extension"""
        try:
            if not file_path:
                return None
            
            ext = os.path.splitext(file_path)[1].lower()
            if not ext:
                return None
            
            ext_to_icon = {
                ".py": "python",
                ".python": "python",
                ".cpp": "cpp",
                ".c": "c",
                ".java": "java",
                ".cs": "cs",
                ".sql": "sql",
                ".asm": "asm",
                ".r": "r",
                ".lua": "lua",
                ".go": "go",
                ".rs": "rs",
                ".swift": "swift",
                ".kt": "kt",
                ".bat": "bat",
                ".sh": "sh",
                ".ps1": "ps1",
                ".html": "HTML",
                ".css": "css",
                ".js": "javascript",
                ".mjs": "javascript",
                ".cjs": "javascript",
            }
            
            icon_key = ext_to_icon.get(ext)
            if not icon_key:
                binary_exts = self._get_non_lang_from_ext().get("ext_binary", [])
                if ext in binary_exts:
                    fallback_path = ICON_LANGUESE.get("unknow") or resource_path("icon/icon_L/icon_languese_unknow.png")
                    if fallback_path and os.path.exists(fallback_path):
                        return QIcon(fallback_path)
                return None
            
            icon_path = ICON_LANGUESE.get(icon_key)
            if icon_path and os.path.exists(icon_path):
                return QIcon(icon_path)
            
            return None
        except Exception as e:
            logger.debug(f"Error loading file icon: {e}")
            return None

    def adjust_tab_width(self, index):
        """Adjust tab width based on filename length - dynamically scales with filename"""
        try:
            tab_text = self.tabFile.tabText(index)
            if not tab_text:
                return
            
            min_width = 80
            char_width = 6
            calculated_width = min_width + (len(tab_text) * char_width)
            
            max_width = 300
            final_width = min(calculated_width, max_width)
            
            self.tab_bar.setTabSizeHint(index, QSize(final_width, 30))
            self.tab_bar.update()
        except Exception as e:
            logger.debug(f"Tab width adjustment error: {e}")
    
    def set_tab_icon(self, index, file_path):
        """Set icon for tab based on file extension"""
        try:
            if not file_path:
                return
            
            icon = self.get_file_icon(file_path)
            if icon:
                self.tabFile.setTabIcon(index, icon)
        except Exception as e:
            logger.debug(f"Error setting tab icon: {e}")



    def auto_open_file_recent(self):
        config = self._load_config()
        opened_any = False
        for file_path, file_name in config.get("file_used", {}).items():
            if os.path.exists(file_path):
                try:
                    ext = os.path.splitext(file_path)[1].lower()
                    if self.check_non_lang_from_ext(ext) and not self.is_non_code_file(ext):
                        continue

                    content = ""
                    if not self.is_non_code_file(ext):
                        with open(file_path, "r", encoding='utf-8') as f:
                            content = f.read()

                    editor = self.create_editor(file_path, content)
                    if not editor:
                        continue
                    
                    tab_index = self.tabFile.addTab(editor, file_name)
                    self.adjust_tab_width(tab_index)
                    self.set_tab_icon(tab_index, file_path)
                    
                    opened_any = True
                except Exception as e:
                    logger.error(f"Error opening recent file {file_path}: {e}")
        
        if opened_any:
            self.tabFile.setCurrentIndex(0)
        
        self.check_no_file()

    def delete_file(self):
        idx = self.tabFile.currentIndex()
        if idx < 0:
            return

        editor = self.tabFile.widget(idx)
        file_path = editor.property("file_path")
        
        if not file_path:
            self.close_tab(idx)
            return
        msg = QMessageBox(self)
        msg.setWindowTitle("Xác nhận xóa")
        msg.setText(f"Bạn có chắc chắn muốn xóa vĩnh viễn file này?\n{file_path}")
        msg.setIcon(QMessageBox.Warning)
        yes_btn = msg.addButton("Xóa", QMessageBox.YesRole)
        no_btn = msg.addButton("Hủy", QMessageBox.NoRole)
        msg.exec_()

        if msg.clickedButton() == yes_btn:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                self.close_tab(idx)
            except Exception as e:
                QMessageBox.critical(self, "Lỗi", f"Không thể xóa file:\n{str(e)}")

    def create_terminal_widget(self):
        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        # Terminal header with title and close button
        header = QWidget()
        header.setFixedHeight(30)
        header.setStyleSheet("background-color: #252526; border-bottom: 1px solid #3c3c3c;")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 4, 4, 4)
        header_layout.setSpacing(0)
        
        title = QLabel("Terminal")
        title.setStyleSheet("font-weight: bold; color: #cccccc; font-size: 12px;")
        header_layout.addWidget(title)
        header_layout.addStretch()
        
        clear_btn = QPushButton("🗑️")
        clear_btn.setFixedSize(24, 24)
        clear_btn.setToolTip("Clear console")
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #858585;
                border: none;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #0e639c;
                color: #ffffff;
                border-radius: 2px;
            }
        """)
        clear_btn.clicked.connect(lambda: self.terminal_output.clear() if self.terminal_output else None)
        header_layout.addWidget(clear_btn)
        
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #858585;
                border: none;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #c42b1c;
                color: #ffffff;
                border-radius: 2px;
            }
        """)
        close_btn.clicked.connect(lambda: container.hide())
        header_layout.addWidget(close_btn)
        
        layout.addWidget(header)
        
        self.terminal_tabs = QTabWidget(container)
        self.terminal_output = QTextEdit(container)
        self.terminal_output.setReadOnly(True)
        self.terminal_output.setStyleSheet("background-color: #1e1e1e; color: #d4d4d4; border: none; font-family: Consolas; font-size: 11px;")
        layout.addWidget(self.terminal_tabs, 0)
        layout.addWidget(self.terminal_output, 1)
        return container

    def ensure_terminal_tab(self, name):
        index = -1
        for i in range(self.terminal_tabs.count()):
            if self.terminal_tabs.tabText(i) == name:
                index = i
                break
        if index == -1:
            index = self.terminal_tabs.addTab(QWidget(), name)
        self.terminal_tabs.setCurrentIndex(index)

    def append_terminal_output(self, text):
        if not self.terminal_container:
            return
        self.terminal_container.show()
        self.terminal_output.append(text)

    def register_extension_widget(self, name, widget):
        if not self.extension_container or not self.extension_tabs:
            return
        index = -1
        for i in range(self.extension_tabs.count()):
            if self.extension_tabs.tabText(i) == name:
                index = i
                break
        if index == -1:
            index = self.extension_tabs.addTab(widget, name)
        else:
            self.extension_tabs.removeTab(index)
            index = self.extension_tabs.addTab(widget, name)
        self.extension_tabs.setCurrentIndex(index)
        self.extension_container.show()

    def _get_run_info(self, file_path):
        ext = os.path.splitext(str(file_path))[1].lower()
        lang = self.ext_to_lang.get(ext)
        if not lang:
            return None, None
        run_info = TYPE_FILE.get(lang)
        return lang, run_info

    def _start_process(self, program, args, on_output, on_finished):
        process = QProcess(self)
        process.setProgram(program)
        process.setArguments(args)
        process.setProcessChannelMode(QProcess.MergedChannels)
        process.readyReadStandardOutput.connect(on_output)
        process.readyReadStandardError.connect(on_output)
        process.finished.connect(on_finished)
        process.start()
        return process

    def find_runner_for_file(self, file_path):
        """
        Find runner for file using priority chain:
        1. Code-runner extension supporting this language
        2. Another code-runner extension
        3. Internal run syntax
        4. None (error)
        
        Returns: (runner_type, runner_command, runner_name)
            runner_type: "extension", "internal", or None
            runner_command: built run command or internal syntax list
            runner_name: display name of runner
        """
        try:
            hooks = get_extension_hooks()
        except ImportError:
            hooks = None
        
        # Get file extension and language
        ext = Path(file_path).suffix.lower()
        lang = self.ext_to_lang.get(ext, "").lower()
        
        if hooks and lang:
            # Priority 1: Code-runner extension supporting this language
            all_runners = hooks.get_code_runner_extensions()
            
            # First, try to find extension with specific language support
            for runner_ext in all_runners:
                supported_langs = runner_ext.get("languages", [])
                if lang in supported_langs:
                    run_cmd = runner_ext.get("run_command")
                    if run_cmd:
                        logger.info(f"Found code-runner extension for {lang}: {runner_ext.get('displayName')}")
                        return "extension", run_cmd, runner_ext.get("displayName")
            
            # Priority 2: Any code-runner extension with run_command
            for runner_ext in all_runners:
                run_cmd = runner_ext.get("run_command")
                if run_cmd:
                    logger.info(f"Using fallback code-runner extension: {runner_ext.get('displayName')}")
                    return "extension", run_cmd, runner_ext.get("displayName")
        
        # Priority 3: Internal run syntax
        run_syntax = TYPE_RUN_SYNTAX.get(ext)
        if run_syntax:
            logger.info(f"Using built-in runner for {lang}")
            return "internal", run_syntax, "Built-in Runner"
        
        # Priority 4: Error
        logger.warning(f"No runner found for {lang} ({ext})")
        return None, None, None

    def select_web_browser(self, preferred_browser: str = None):
        """Chọn trình duyệt web để mở HTML/CSS/JS (ưu tiên cài đặt thủ công hoặc trình duyệt phổ biến)."""
        pref = preferred_browser if preferred_browser is not None else getattr(self, "web_browser", "auto")
        return select_web_browser(pref)

    def _find_or_create_web_entry(self, file_path: str) -> str:
        """
        Trả về file HTML để mở trên trình duyệt:
        - Nếu file là .html/.htm: trả về chính nó.
        - Nếu file là .css/.js: tìm file .html cùng thư mục có tham chiếu đến nó;
          nếu không có thì tạo trang HTML preview tạm để trình duyệt chạy trực tiếp.
        """
        p = Path(os.path.abspath(file_path))
        ext = p.suffix.lower()
        if ext in (".html", ".htm"):
            return str(p)

        # Tìm file HTML cùng thư mục có nhúng file CSS/JS hiện tại
        html_candidates = sorted(
            [f for f in p.parent.iterdir() if f.is_file() and f.suffix.lower() in (".html", ".htm")],
            key=lambda f: (0 if f.name.lower() in ("index.html", "index.htm") else (1 if f.stem == p.stem else 2), f.name.lower())
        )
        target_name_lower = p.name.lower()
        for candidate in html_candidates:
            try:
                content = candidate.read_text(encoding="utf-8", errors="ignore").lower()
                if target_name_lower in content:
                    return str(candidate)
            except Exception:
                continue

        # Không có HTML liên kết -> tạo file HTML preview tạm
        preview_dir = Path(tempfile.gettempdir()) / "vncode_web_preview"
        preview_dir.mkdir(parents=True, exist_ok=True)
        slug = hashlib.md5(str(p).encode("utf-8")).hexdigest()[:10]
        preview_path = preview_dir / f"preview_{p.stem}_{slug}.html"
        file_uri = p.as_uri()
        safe_name = html_module.escape(p.name)

        if ext == ".css":
            preview_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CSS Preview - {safe_name}</title>
    <link rel="stylesheet" href="{file_uri}">
</head>
<body>
    <div id="app" class="container">
        <header>
            <h1>CSS Preview: {safe_name}</h1>
            <nav><a href="#section">Link mẫu</a> | <a href="#form">Form mẫu</a></nav>
        </header>
        <main id="section" class="card">
            <h2>Tiêu đề mẫu</h2>
            <p>Đoạn văn bản mẫu để kiểm tra định dạng từ file <strong>{safe_name}</strong>.</p>
            <ul>
                <li>Mục danh sách 1</li>
                <li>Mục danh sách 2</li>
            </ul>
            <form id="form">
                <input type="text" placeholder="Ô nhập mẫu">
                <button type="button">Nút mẫu</button>
            </form>
        </main>
    </div>
</body>
</html>
"""
        else:
            preview_html = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>JS Runner - {safe_name}</title>
    <style>
        body {{ background: #1e1e1e; color: #d4d4d4; font-family: Consolas, monospace; padding: 16px; margin: 0; }}
        h2 {{ color: #569cd6; margin-top: 0; }}
        #vncode-console {{ background: #141414; border: 1px solid #3c3c3c; padding: 12px; min-height: 160px; white-space: pre-wrap; border-radius: 4px; }}
        .log-warn {{ color: #dcdcaa; }}
        .log-err {{ color: #f48771; }}
    </style>
</head>
<body>
    <h2>JavaScript Runner: {safe_name}</h2>
    <div id="app"></div>
    <pre id="vncode-console"></pre>
    <script>
        (function() {{
            const box = document.getElementById('vncode-console');
            function appendLine(text, cls) {{
                const span = document.createElement('div');
                if (cls) span.className = cls;
                span.textContent = text;
                box.appendChild(span);
            }}
            function formatArgs(args) {{
                return Array.from(args).map(a => {{
                    if (typeof a === 'object' && a !== null) {{
                        try {{ return JSON.stringify(a, null, 2); }} catch (_) {{ return String(a); }}
                    }}
                    return String(a);
                }}).join(' ');
            }}
            const origLog = console.log, origWarn = console.warn, origErr = console.error, origInfo = console.info;
            console.log = function() {{ appendLine(formatArgs(arguments)); origLog.apply(console, arguments); }};
            console.info = function() {{ appendLine(formatArgs(arguments)); origInfo.apply(console, arguments); }};
            console.warn = function() {{ appendLine('[WARN] ' + formatArgs(arguments), 'log-warn'); origWarn.apply(console, arguments); }};
            console.error = function() {{ appendLine('[ERROR] ' + formatArgs(arguments), 'log-err'); origErr.apply(console, arguments); }};
            window.addEventListener('error', function(e) {{
                appendLine('[Uncaught Error] ' + e.message + ' (line ' + e.lineno + ')', 'log-err');
            }});
            window.addEventListener('unhandledrejection', function(e) {{
                appendLine('[Unhandled Promise Rejection] ' + e.reason, 'log-err');
            }});
        }})();
    </script>
    <script src="{file_uri}"></script>
</body>
</html>
"""
        preview_path.write_text(preview_html, encoding="utf-8")
        return str(preview_path)

    def run_web_file(self, file_path: str):
        """Mở file HTML, CSS hoặc JavaScript bằng trình duyệt web đã chọn."""
        try:
            target_html = self._find_or_create_web_entry(file_path)
            browser_name, browser_path = self.select_web_browser()
            target_uri = Path(os.path.abspath(target_html)).as_uri()

            if browser_path and os.path.isfile(browser_path):
                subprocess.Popen(
                    [browser_path, target_uri],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            else:
                webbrowser.open(target_uri)

            msg = f"Opening in {browser_name}: {target_html}"
            logger.info(msg)
            if self.terminal_output:
                self.terminal_output.append(msg + "\n")
            if self.statusBar:
                self.statusBar.showMessage(f"Đang chạy bằng {browser_name}: {os.path.basename(target_html)}", 4000)
        except Exception as e:
            logger.error(f"Error opening web file in browser: {e}")
            QMessageBox.warning(self, "Lỗi", f"Không thể mở trình duyệt cho '{os.path.basename(file_path)}':\n{e}")

    def run_current_file(self):
        if not self.tabFile.currentWidget():
            QMessageBox.warning(self, "Warning", "No file is open.")
            return

        editor = self.tabFile.currentWidget()
        file_path = editor.property("file_path")
        if not file_path:
            QMessageBox.warning(self, "Warning", "File chưa lưu. Save trước khi run.")
            return

        ext = Path(file_path).suffix.lower()
        if ext in (".html", ".htm", ".css", ".js"):
            self.run_web_file(file_path)
            return

        # Use priority chain to find runner
        runner_type, runner_cmd, runner_name = self.find_runner_for_file(file_path)
        
        if not runner_type:
            ext = Path(file_path).suffix.lower()
            QMessageBox.warning(self, "Warning", f"No runner available for '{ext}'.")
            return
        
        ext = Path(file_path).suffix.lower()
        
        # For extension runners, replace {file} placeholder
        if runner_type == "extension":
            run_syntax = [runner_cmd.replace("{file}", file_path)]
        else:
            # Internal runner
            run_syntax = runner_cmd
        
        # Calculate output name for compiled languages
        file_name_no_ext = Path(file_path).stem
        out_path = str(Path(file_path).parent / file_name_no_ext)
        if os.name == 'nt':
            out_path += '.exe'

        # Build argument list from run_syntax
        args = [a.format(file=file_path, out=out_path) for a in run_syntax]
        program = args[0]
        program_args = args[1:]
        
        # Log runner info
        if self.terminal_output:
            self.terminal_output.append(f"Using: {runner_name}\n")

        # Stop old process if running
        if self.process and self.process.state() != QProcess.NotRunning:
            self.process.kill()
            self.process.waitForFinished(1000)

        # Env UTF-8 cho child process
        env = QProcessEnvironment.systemEnvironment()
        env.insert("PYTHONIOENCODING", "utf-8")
        env.insert("PYTHONUTF8", "1")

        # Check if compiled language (has {out} in syntax = needs compile then run)
        compiled_exts = ['.cpp', '.c', '.rs']
        if ext in compiled_exts:
            if self.terminal_output:
                self.terminal_output.append(f"Compiling: {program} {' '.join(program_args)}\n")
                self.terminal_container.show()
            compile_proc = QProcess(self)
            compile_proc.setProcessEnvironment(env)
            compile_proc.setProcessChannelMode(QProcess.MergedChannels)
            compile_proc.readyReadStandardOutput.connect(self.on_process_output)
            compile_proc.readyReadStandardError.connect(self.on_process_output)
            self.process = compile_proc

            def on_compile_done(exit_code, exit_status):
                if exit_code != 0:
                    if self.terminal_output:
                        self.terminal_output.append("Compilation failed.\n")
                    self.process = None
                    return
                if self.terminal_output:
                    self.terminal_output.append(f"Running: {out_path}\n")
                run_proc = QProcess(self)
                run_proc.setProcessEnvironment(env)
                run_proc.setProcessChannelMode(QProcess.MergedChannels)
                run_proc.readyReadStandardOutput.connect(self.on_process_output)
                run_proc.readyReadStandardError.connect(self.on_process_output)
                run_proc.finished.connect(self.on_process_finished)
                self.process = run_proc
                run_proc.start(out_path)

            compile_proc.finished.connect(on_compile_done)
            compile_proc.start(program, program_args)
        else:
            # Interpreted language: run directly
            if self.terminal_output:
                self.terminal_output.append(f"Running: {program} {' '.join(program_args)}\n")
                self.terminal_container.show()
            self.process = QProcess(self)
            self.process.setProcessEnvironment(env)
            self.process.setProcessChannelMode(QProcess.MergedChannels)
            self.process.readyReadStandardOutput.connect(self.on_process_output)
            self.process.readyReadStandardError.connect(self.on_process_output)
            self.process.finished.connect(self.on_process_finished)
            self.process.start(program, program_args)

    def on_process_output(self):
        if not self.process:
            return
        data = self.process.readAllStandardOutput().data()
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = data.decode("cp65001")
            except UnicodeDecodeError:
                text = data.decode("latin-1")
        if text and self.terminal_output:
            self.terminal_output.append(text.replace('\r', ''))

    def on_process_finished(self, exit_code, exit_status):
        if self.terminal_output:
            self.terminal_output.append(f"\nProcess finished with exit code {exit_code}\n")
        self.process = None

    def stop_process(self):
        if self.process and self.process.state() == QProcess.Running:
            self.process.kill()
            if self.terminal_output:
                self.terminal_output.append("\n[Stopped by user]\n")
            self.process = None

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Open File", "", "All Files (*)")
        if not file_path:
            return

        ext = os.path.splitext(file_path)[1].lower()
        if self.check_non_lang_from_ext(ext) and not self.is_non_code_file(ext):
            QMessageBox.information(
                self, "Thông báo",
                f"Định dạng '{ext}' hiện chưa được hỗ trợ trình xem phù hợp trong VNCode."
            )
            return

        abs_path = os.path.abspath(file_path)
        
        for i in range(self.tabFile.count()):
            widget = self.tabFile.widget(i)
            if widget.property("file_path") == abs_path:
                self.tabFile.setCurrentIndex(i)
                return

        try:
            file_name = os.path.basename(file_path)
            is_non_code = self.is_non_code_file(ext)
            
            content = ""
            if not is_non_code:
                with open(file_path, "r", encoding='utf-8') as f:
                    content = f.read()
            
            curr_idx = self.tabFile.currentIndex()
            if curr_idx >= 0 and not is_non_code:
                curr_editor = self.tabFile.currentWidget()
                if (self.tabFile.tabText(curr_idx) == "Untitled" 
                        and hasattr(curr_editor, 'toPlainText') 
                        and not curr_editor.toPlainText()):
                    curr_editor.setPlainText(content)
                    curr_editor.setProperty("file_path", abs_path)
                    self.tabFile.setTabText(curr_idx, file_name)
                    self.adjust_tab_width(curr_idx)
                    self.set_tab_icon(curr_idx, abs_path)
                    tab_index = curr_idx
                else:
                    editor = self.create_editor(file_path, content)
                    if not editor:
                        return
                    tab_index = self.tabFile.addTab(editor, file_name)
                    self.adjust_tab_width(tab_index)
                    self.set_tab_icon(tab_index, abs_path)
            else:
                editor = self.create_editor(file_path, content)
                if not editor:
                    return
                tab_index = self.tabFile.addTab(editor, file_name)
                self.adjust_tab_width(tab_index)
                self.set_tab_icon(tab_index, abs_path)
            
            self.tabFile.setCurrentIndex(tab_index)
            
            config = self._load_config()
            config["file_used"][abs_path] = file_name
            self._save_config(config)
            
            self.check_no_file()
        except Exception as e:
            logger.error(f"Open file error: {e}")

    def check_no_file(self):
        if self.tabFile.count() == 0:
            if self.label is None:
                self.label = QLabel("Vui lòng chọn New hoặc Open để bắt đầu.")
                self.label.setAlignment(Qt.AlignCenter)
                self.label.setStyleSheet("color: #ac2222; font-size: 16px;")
                self.mainlayout.addWidget(self.label, 1)
            else:
                self.label.show()
        else:
            if self.label is not None:
                self.label.hide()
                
    def clean_label(self):
        if self.label:
            self.label.hide()
    
    def new_file(self):
        try:
            editor = self.create_editor(content="")
            tab_index = self.tabFile.addTab(editor, "Untitled")
            self.adjust_tab_width(tab_index)
            self.tabFile.setCurrentIndex(tab_index)
            self.check_no_file()
        except Exception as e:
            logger.error(f"Error creating new file: {e}")
    
    def save_file(self):
        # check có file được chọn không
        idx = self.tabFile.currentIndex()
        if idx < 0:
            QMessageBox.warning(self, "Lỗi", "Chưa có file nào được mở để lưu.")
            return
            
        editor = self.tabFile.currentWidget()
        if getattr(editor, 'is_binary', False) or not hasattr(editor, 'toPlainText'):
            # File dạng binary / non-code editor: lưu dữ liệu nhị phân chuyên dụng
            if hasattr(editor, 'save_binary_file'):
                editor.save_binary_file()
                self.clean_label()
            return
            
        current_path = editor.property("file_path")
        
        try:
            if current_path:
                with open(current_path, "w", encoding='utf-8') as f:
                    f.write(editor.toPlainText())
            else:
                file_path, _ = QFileDialog.getSaveFileName(self, "Save File", "", self._build_save_filter())
                
                if file_path:
                    abs_path = os.path.abspath(file_path)
                    file_name = os.path.basename(file_path)
                    
                    with open(file_path, "w", encoding='utf-8') as f:
                        f.write(editor.toPlainText())
                    
                    editor.setProperty("file_path", abs_path)
                    self.tabFile.setTabText(idx, file_name)
                    self.adjust_tab_width(idx)
                    self.set_tab_icon(idx, abs_path)
                    
                    config = self._load_config()
                    config["file_used"][abs_path] = file_name
                    self._save_config(config)
                else:
                    return
            self.setProperty_tabfile_non_exist(idx)
            self.clean_label()
        except Exception as e:
            logger.error(f"Save error: {e}")
    
    def save_as_file(self):
        idx = self.tabFile.currentIndex()
        if idx < 0:
            QMessageBox.warning(self, "Lỗi", "Chưa có file nào được mở để lưu.")
            return
            
        editor = self.tabFile.currentWidget()
        if getattr(editor, 'is_binary', False) or not hasattr(editor, 'toPlainText'):
            return
            
        try:
            file_path, _ = QFileDialog.getSaveFileName(self, "Save as File", "", self._build_save_filter())
            if file_path:
                abs_path = os.path.abspath(file_path)
                file_name = os.path.basename(file_path)
                with open(file_path, "w", encoding='utf-8') as f:
                    f.write(editor.toPlainText())
                
                editor.setProperty("file_path", abs_path)
                self.tabFile.setTabText(idx, file_name)
                self.adjust_tab_width(idx)
                self.set_tab_icon(idx, abs_path)
                
                config = self._load_config()
                config["file_used"][abs_path] = file_name
                self._save_config(config)
        except Exception as e:
            logger.error(f"Save As error: {e}")

    def _build_save_filter(self):
        parts = []
        for exts, lang in TYPE_FILE.items():
            ext_str = f"*{exts}"
            parts.append(f"{lang} Files ({ext_str})")
        parts.append("HTML Files (*.html)")
        parts.append("CSS Files (*.css)")
        parts.append("JavaScript Files (*.js)")
        parts.append("Markdown Files (*.md)")
        parts.append("All Files (*)")
        return ";;".join(parts)

    def exit_app(self):
        self.close()

    def open_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Settings")
        dialog.setMinimumWidth(480)
        dialog.setStyleSheet("""
            QDialog { background-color: #252526; color: #d4d4d4; }
            QLabel { color: #d4d4d4; font-size: 13px; }
            QComboBox, QTextEdit {
                background-color: #1e1e1e; color: #d4d4d4;
                border: 1px solid #3c3c3c; padding: 4px 6px; border-radius: 3px;
            }
            QPushButton {
                background-color: #2d2d2d; color: #d4d4d4;
                border: 1px solid #3c3c3c; padding: 5px 12px; border-radius: 3px;
            }
            QPushButton:hover { background-color: #3c3c3c; border-color: #007acc; }
        """)
        layout = QVBoxLayout(dialog)

        color_label = QLabel("Theme color:", dialog)
        layout.addWidget(color_label)
        color_combo = QComboBox(dialog)
        color_combo.addItem("Dark", "#1e1e1e")
        color_combo.addItem("Blue", "#001f3f")
        current_index = 0
        for i in range(color_combo.count()):
            if color_combo.itemData(i) == self.theme_color:
                current_index = i
                break
        color_combo.setCurrentIndex(current_index)
        layout.addWidget(color_combo)

        # Mục chọn trình duyệt web (tự động ưu tiên hoặc chọn thủ công)
        browser_label = QLabel("Trình duyệt Web (chạy HTML / CSS / JavaScript):", dialog)
        layout.addWidget(browser_label)
        browser_row = QHBoxLayout()
        browser_combo = QComboBox(dialog)
        browser_combo.addItem("Tự động (Ưu tiên trình duyệt phổ biến)", "auto")

        detected_browsers = detect_available_browsers()
        for b_name, b_path in detected_browsers:
            browser_combo.addItem(f"{b_name} — {b_path}", b_path)

        curr_browser = getattr(self, "web_browser", "auto") or "auto"
        matched_idx = 0
        for i in range(browser_combo.count()):
            item_val = browser_combo.itemData(i)
            if item_val and os.path.normcase(str(item_val)) == os.path.normcase(str(curr_browser)):
                matched_idx = i
                break
        if matched_idx == 0 and curr_browser.lower() != "auto":
            browser_combo.addItem(f"Thủ công: {os.path.basename(curr_browser)} — {curr_browser}", curr_browser)
            matched_idx = browser_combo.count() - 1
        browser_combo.setCurrentIndex(matched_idx)

        browse_browser_btn = QPushButton("Chọn thủ công...", dialog)
        def on_browse_browser():
            file_filter = "Executable (*.exe);;All Files (*)" if os.name == "nt" else "All Files (*)"
            chosen_path, _ = QFileDialog.getOpenFileName(dialog, "Chọn trình duyệt web", "", file_filter)
            if chosen_path:
                abs_chosen = os.path.abspath(chosen_path)
                for i in range(browser_combo.count()):
                    if browser_combo.itemData(i) and os.path.normcase(str(browser_combo.itemData(i))) == os.path.normcase(abs_chosen):
                        browser_combo.setCurrentIndex(i)
                        return
                browser_combo.addItem(f"Thủ công: {os.path.basename(abs_chosen)} — {abs_chosen}", abs_chosen)
                browser_combo.setCurrentIndex(browser_combo.count() - 1)

        browse_browser_btn.clicked.connect(on_browse_browser)
        browser_row.addWidget(browser_combo, 1)
        browser_row.addWidget(browse_browser_btn)
        layout.addLayout(browser_row)

        header_label = QLabel("Markdown HTML Header:", dialog)
        layout.addWidget(header_label)
        header_html_setting = QTextEdit()
        curr_header = getattr(self, "header_markdown", "") or DEFAULT_MARKDOWN_HEADER
        header_html_setting.setPlainText(curr_header)
        header_html_setting.setPlaceholderText("Chỉnh HTML header/style mặc định cho markdown (<header> và <body> đã có sẵn)")
        layout.addWidget(header_html_setting)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel, dialog)
        layout.addWidget(buttons)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        
        if dialog.exec_() == QDialog.Accepted:
            self.theme_color = color_combo.currentData()
            self.web_browser = browser_combo.currentData() or "auto"
            new_header = header_html_setting.toPlainText().strip()
            self.header_markdown = new_header if new_header else DEFAULT_MARKDOWN_HEADER
            self.setStyleSheet(self.styleSheet().replace("#1e1e1e", self.theme_color))
            config = self._load_config()
            config["theme_color"] = self.theme_color
            config["web_browser"] = self.web_browser
            config["header_markdown"] = self.header_markdown
            config.pop("language", None)
            self._save_config(config)

    def run_multicore(self):
        file_path = self.get_current_file_path()
        if not file_path:
            QMessageBox.warning(self, "Lỗi", "Không có file nào đang được mở.")
            return
        lang, run_info = self._get_run_info(file_path)
        if not run_info:
            QMessageBox.warning(self, "Lỗi", f"Không hỗ trợ chạy đa nhân cho ngôn ngữ '{lang or 'unknown'}'.")
            return
        # Compiled languages need compilation first
        if "run" in run_info:
            QMessageBox.warning(self, "Lỗi", f"Không hỗ trợ chạy đa nhân cho ngôn ngữ biên dịch ({lang}).")
            return
        count, ok = QInputDialog.getInt(self, "Run Multi-core", "Số tiến trình:", 2, 1, max(os.cpu_count() or 4, 2))
        if not ok or count <= 0:
            return
        self.ensure_terminal_tab("Multi-core")
        self.terminal_output.clear()
        self.terminal_container.show()
        for p in self.multi_processes:
            if p.state() != QProcess.NotRunning:
                p.kill()
        self.multi_processes = []

        out_path = os.path.splitext(str(file_path))[0]
        cmd = run_info["cmd"]
        args = [a.replace("{file}", str(file_path)).replace("{out}", out_path) for a in run_info["args"]]

        for i in range(count):
            process = QProcess(self)
            process.setProgram(cmd)
            process.setArguments(args)
            process.setProcessChannelMode(QProcess.MergedChannels)
            index = i
            def handle_output(idx=index, proc=process):
                data_out = proc.readAllStandardOutput().data().decode("utf-8", errors="ignore")
                data_err = proc.readAllStandardError().data().decode("utf-8", errors="ignore")
                text = ""
                if data_out:
                    text += f"[{idx}] {data_out}"
                if data_err:
                    text += f"[{idx}] {data_err}"
                if text:
                    self.append_terminal_output(text)
            process.readyReadStandardOutput.connect(handle_output)
            process.readyReadStandardError.connect(handle_output)
            def handle_finished(idx=index):
                self.append_terminal_output(f"Process {idx} finished.")
            process.finished.connect(handle_finished)
            self.multi_processes.append(process)
            process.start()
            
    def apply_ide_theme(self, colors: dict):
        """Apply colors from an extension theme to the whole IDE."""
        if not colors:
            return
            
        bg = colors.get("editor.background")
        fg = colors.get("editor.foreground", "#d4d4d4")
        sidebar_bg = colors.get("sideBar.background", bg)
        status_bg = colors.get("statusBar.background", "#007acc")
        
        if bg:
            self.theme_color = bg
            # Update base stylesheet
            style = self.styleSheet()
            # This is a bit simplified, but updates the main bg
            self.setStyleSheet(f"""
                QMainWindow, QWidget {{ background-color: {bg}; color: {fg}; }}
                QTextEdit {{ background-color: {bg}; color: {fg}; }}
                QMenuBar {{ background-color: {sidebar_bg}; color: {fg}; }}
                QStatusBar {{ background-color: {status_bg}; color: {fg}; }}
                QTabBar::tab {{ background-color: {sidebar_bg}; }}
                QTabBar::tab:selected {{ background-color: {bg}; border-bottom: 2px solid {status_bg}; }}
            """)
            
            # Save to config
            config = self._load_config()
            config["theme_color"] = bg
            self._save_config(config)

    def register_extension_snippets(self, lang: str, completions: list):
        """Register snippets from an extension for use in the editor."""
        self.extension_snippets[lang].extend(completions)
        logger.info(f"Registered {len(completions)} snippets for {lang}")

    def show_marketplace(self):
        """Show the marketplace sidebar."""
        self.sidebar.show()
        self.toggle_ext_panel_action.setChecked(True)

    def toggle_extension_panel(self):
        """Toggle the marketplace sidebar visibility."""
        if self.sidebar.isVisible():
            self.sidebar.hide()
            self.toggle_ext_panel_action.setChecked(False)
        else:
            self.show_marketplace()

    def show_find_widget(self):
        """Show the find widget and focus on the input field."""
        self.find_widget.show()
        self.find_input.setFocus()
        self.find_input.selectAll()

    def hide_find_widget(self):
        """Hide the find widget and clear highlights."""
        self.find_widget.hide()
        self.clear_find_highlights()

    def on_find_text_changed(self, text):
        """Called when find text changes - update highlights."""
        self.find_matches.clear()
        self.current_find_index = 0
        self.find_counter.setText("0/0")
        
        if not text or not self.current_file:
            self.clear_find_highlights()
            return
        
        # Get the current editor
        current_editor = self.tabFile.currentWidget()
        if not current_editor:
            return
        
        # Find all matches
        doc = current_editor.document()
        cursor = QTextCursor(doc)
        
        while not cursor.isAtEnd():
            cursor = doc.find(text, cursor)
            if cursor.isNull():
                break
            self.find_matches.append(cursor.block().blockNumber())
        
        # Update counter and highlight first match
        if self.find_matches:
            self.find_counter.setText(f"1/{len(self.find_matches)}")
            self.highlight_find_match(0)
        else:
            self.find_counter.setText("0/0")
            self.clear_find_highlights()

    def find_next(self):
        """Find next occurrence."""
        if not self.find_matches or not self.find_input.text():
            return
        
        self.current_find_index = (self.current_find_index + 1) % len(self.find_matches)
        self.find_counter.setText(f"{self.current_find_index + 1}/{len(self.find_matches)}")
        self.highlight_find_match(self.current_find_index)

    def find_previous(self):
        """Find previous occurrence."""
        if not self.find_matches or not self.find_input.text():
            return
        
        self.current_find_index = (self.current_find_index - 1) % len(self.find_matches)
        self.find_counter.setText(f"{self.current_find_index + 1}/{len(self.find_matches)}")
        self.highlight_find_match(self.current_find_index)

    def highlight_find_match(self, index):
        """Highlight the match at the specified index."""
        if not self.current_file or index >= len(self.find_matches):
            return
        
        current_editor = self.tabFile.currentWidget()
        if not current_editor:
            return
        
        doc = current_editor.document()
        block = doc.findBlockByNumber(self.find_matches[index])
        text_to_find = self.find_input.text()
        
        # Clear previous highlights
        self.clear_find_highlights()
        
        # Highlight all matches with yellow
        cursor = QTextCursor(doc)
        while not cursor.isAtEnd():
            cursor = doc.find(text_to_find, cursor)
            if cursor.isNull():
                break
            cursor.mergeCharFormat(self.find_format)
        
        # Move cursor to current match
        cursor = QTextCursor(doc)
        cursor.movePosition(QTextCursor.Start)
        for _ in range(block.blockNumber()):
            cursor.movePosition(QTextCursor.NextBlock)
        
        # Find the text in this block
        pos = block.text().find(text_to_find)
        if pos >= 0:
            cursor.movePosition(QTextCursor.StartOfBlock)
            cursor.movePosition(QTextCursor.Right, QTextCursor.MoveAnchor, pos)
            cursor.movePosition(QTextCursor.Right, QTextCursor.KeepAnchor, len(text_to_find))
            current_editor.setTextCursor(cursor)
            current_editor.ensureCursorVisible()

    def clear_find_highlights(self):
        """Clear all find highlights from the current editor."""
        if not self.current_file:
            return
        
        current_editor = self.tabFile.currentWidget()
        if not current_editor:
            return
        
        # Clear all formatting
        doc = current_editor.document()
        cursor = QTextCursor(doc)
        cursor.select(QTextCursor.Document)
        default_format = QTextCharFormat()
        cursor.setCharFormat(default_format)

    def get_installed_extensions_info(self) -> list:
        """
        Get info about all installed extensions (for auto-load/integration).
        
        Returns:
            List of dicts with: displayName, description, version, has_theme, has_snippets
        """
        installed = auto_load_extensions()
        
        result = []
        for ext in installed:
            contributions = ext.get("contributions", {})
            info = {
                "displayName": ext.get("displayName", ext.get("name", "Unknown")),
                "description": ext.get("description", ""),
                "version": ext.get("version", "Unknown"),
                "has_theme": len(contributions.get("themes", [])) > 0,
                "has_snippets": len(contributions.get("snippets", [])) > 0,
                "has_language": len(contributions.get("languages", [])) > 0,
                "namespace": ext.get("namespace", ""),
                "name": ext.get("name", ""),
            }
            result.append(info)
        
        return result

    def get_extension_commands(self) -> dict:
        """
        Get all available commands from installed extensions.
        
        Returns:
            Dict mapping command IDs to command info dicts.
        """
        ext_commands = {}
        
        for ext in list_installed():
            contributions = ext.get("contributions", {})
            for cmd in contributions.get("commands", []):
                cmd_id = cmd.get("command", "")
                if cmd_id:
                    ext_commands[cmd_id] = {
                        "title": cmd.get("title", cmd_id),
                        "category": cmd.get("category", "Extension"),
                        "description": cmd.get("description", ""),
                        "extension": ext.get("displayName", ext.get("name", "Unknown")),
                    }
        
        return ext_commands

    def get_extension_runners(self) -> dict:
        """
        Get code runners from extensions.
        Returns dict with language -> runner command mapping.
        """
        runners = {}
        
        for ext in list_installed():
            contributions = ext.get("contributions", {})
            for cmd in contributions.get("commands", []):
                cmd_id = cmd.get("command", "").lower()
                if "run" in cmd_id or "execute" in cmd_id or "code" in cmd_id:
                    title = cmd.get("title", "").lower()
                    if any(x in title for x in ["run", "execute", "test"]):
                        ext_name = ext.get("displayName", ext.get("name", "Unknown"))
                        if ext_name not in runners:
                            runners[ext_name] = []
                        runners[ext_name].append({
                            "command": cmd_id,
                            "title": cmd.get("title", "Run"),
                            "description": cmd.get("description", ""),
                        })
        
        return runners
    
    def auto_check_current_file_used(self):
        config = self._load_config()
        file_used = config.get("file_used", {})
        valid_files = {path: name for path, name in file_used.items() if os.path.exists(path)}
        
        if len(valid_files) != len(file_used):
            config["file_used"] = valid_files
            self._save_config(config)


    def collect_symbols_from_project(self, current_file: str, ext: str, prefix: str, lang_key: str) -> list[str]:
        """
        Thu thập symbol từ các file khác trong cùng thư mục (và subfolder),
        giống cách Sublime Text quét toàn project để gợi ý.
        """
        try:
            if not current_file or not prefix:
                return []
            base = Path(current_file).resolve().parent
        except Exception:
            return []

        prefix_lower = prefix.lower()
        max_files = 80  # Avoid scanning too many files to prevent lag
        collected: list[str] = []
        visited = 0

        try:
            for p in base.rglob(f"*{ext}"):
                if not p.is_file():
                    continue
                try:
                    if p.resolve() == Path(current_file).resolve():
                        continue
                except Exception:
                    pass

                visited += 1
                if visited > max_files:
                    break

                try:
                    text = p.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue

                # Python: use get_buffer_symbols with AST
                if ext == ".py":
                    try:
                        buf_syms = self.get_buffer_symbols(text, lang="python", prefix=prefix)
                        # Use display_label (s[1]) for display in project symbols list
                        collected.extend([s[1] for s in buf_syms if s[0].lower().startswith(prefix_lower)])
                    except Exception:
                        pass
                elif ext in [".c", ".cpp", ".cc", ".h", ".hpp"]:
                    try:
                        cpp_syms = self.get_buffer_symbols_cpp(text, len(text), prefix, lang_key)
                        collected.extend([s[0] for s in cpp_syms if s[0].lower().startswith(prefix_lower)])
                    except Exception:
                        pass
                # Other languages: use common buffer_symbols
                else:
                    try:
                        buf_syms = self.get_buffer_symbols(text, lang=lang_key, prefix=prefix)
                        collected.extend([s for s in buf_syms if s[0].lower().startswith(prefix_lower)])
                    except Exception:
                        pass
        except Exception:
            return []

        # Deduplicate while preserving order
        seen = set()
        out: list[str] = []
        for s in collected:
            key = s.lower()
            if key not in seen:
                seen.add(key)
                out.append(s)
        return out
    
    def _load_extensions(self):
        """Load installed extensions and apply runtime hooks."""
        try:
            
            
            # Load all installed extensions
            extensions = auto_load_extensions()
            if not extensions:
                logger.info("No extensions installed")
                return
            
            logger.info(f"Loading {len(extensions)} extensions...")
            
            # Apply runtime hooks for code runners, LSP, highlighters, etc.
            apply_extension_hooks(extensions)
            self.extension_hooks = get_extension_hooks()
            
            # Add Run buttons for code runner extensions
            self._setup_code_runner_buttons()
            
            logger.info(f"Extensions loaded and hooks applied")
        
        except Exception as e:
            logger.error(f"Failed to load extensions: {e}")
            import traceback
            traceback.print_exc()
    
    def _setup_code_runner_buttons(self):
        """Add toolbar buttons for code runner extensions."""
        try:
            if not self.extension_hooks:
                return
            
            code_runners = self.extension_hooks.get_code_runner_extensions()
            if not code_runners:
                return
            
            # Create or get toolbar
            if not hasattr(self, 'toolbar'):
                self.toolbar = QToolBar("Extensions Toolbar")
                self.toolbar.setIconSize(QSize(16, 16))
                self.toolbar.setMovable(False)
                self.addToolBar(self.toolbar)
            
            # Add separator
            self.toolbar.addSeparator()
            
            # Add buttons for each code runner
            for runner_ext in code_runners:
                display_name = runner_ext.get("displayName", "Run")
                
                # Create action
                run_button = QAction(f"▶ {display_name}", self)
                run_button.setToolTip(f"{display_name} - {runner_ext.get('description', '')}")
                run_button.triggered.connect(self.run_current_file)
                
                self.toolbar.addAction(run_button)
            
            logger.info(f"Added {len(code_runners)} code runner toolbar buttons")
        
        except Exception as e:
            logger.error(f"Failed to setup code runner buttons: {e}")
        

def run():
    app = QApplication(sys.argv)
    screen = Main()
    screen.show()
    sys.exit(app.exec_())

if __name__ == '__main__':
    run()

#2025 VNCORE LAB (VNCode authored by Nguyễn Trường Lâm, Trương Lê Bảo Nam)
#command build: pyinstaller --onedir --noconfirm --hide-console hide-early --icon="icon_VNCode.ico" --add-data "fill_module.py;." --add-data "list_module.py;." --add-data "icon_VNCode.ico;." --add-data "close_hover.svg;." --add-data "close.svg;." --add-data "marketplace_widget.py;." --add-data "api.py;." --add-data "core.py;." --add-data "icon/icon_L;icon/icon_L" run.py
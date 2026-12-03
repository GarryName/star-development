from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication


COLORS = {
    "window": "#111519",
    "panel": "#171D22",
    "panel_header": "#1C242A",
    "panel_soft": "#202A30",
    "tab_active": "#202A30",
    "input": "#11171B",
    "input_border": "#2B363D",
    "text": "#E8EEE8",
    "muted": "#9BA8A8",
    "border": "#2B363D",
    "selection": "#284337",
    "selection_hover": "#304F3F",
    "accent": "#A8F0C2",
    "accent_strong": "#5EE89F",
    "blue": "#81B6FF",
    "success": "#5EE89F",
    "warning": "#F3C777",
    "error": "#E58B82",
}

WINDOW_BG = COLORS["window"]
PANEL_BG = COLORS["panel"]
PANEL_HEADER = COLORS["panel_header"]
TAB_ACTIVE = COLORS["tab_active"]
INPUT = COLORS["input"]
INPUT_BORDER = COLORS["input_border"]
TEXT = COLORS["text"]
MUTED = COLORS["muted"]
BORDER = COLORS["border"]
SELECTION = COLORS["selection"]
SELECTION_HOVER = COLORS["selection_hover"]
SUCCESS = COLORS["success"]
WARNING = COLORS["warning"]
ERROR = COLORS["error"]

SECTION_BG = COLORS["panel"]
SECTION_BORDER = COLORS["border"]
SECTION_TEXT = COLORS["text"]


def apply_star_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(COLORS["window"]))
    palette.setColor(QPalette.WindowText, QColor(COLORS["text"]))
    palette.setColor(QPalette.Base, QColor(COLORS["panel"]))
    palette.setColor(QPalette.AlternateBase, QColor(COLORS["input"]))
    palette.setColor(QPalette.ToolTipBase, QColor(COLORS["input"]))
    palette.setColor(QPalette.ToolTipText, QColor(COLORS["text"]))
    palette.setColor(QPalette.Text, QColor(COLORS["text"]))
    palette.setColor(QPalette.Button, QColor(COLORS["input"]))
    palette.setColor(QPalette.ButtonText, QColor(COLORS["text"]))
    palette.setColor(QPalette.BrightText, QColor(COLORS["error"]))
    palette.setColor(QPalette.Highlight, QColor(COLORS["selection"]))
    palette.setColor(QPalette.HighlightedText, QColor(COLORS["text"]))
    app.setPalette(palette)

    # Build stylesheet using .replace() to avoid f-string brace conflicts
    window = COLORS["window"]
    panel = COLORS["panel"]
    panel_header = COLORS["panel_header"]
    tab_active = COLORS["tab_active"]
    input_col = COLORS["input"]
    input_border = COLORS["input_border"]
    text = COLORS["text"]
    muted = COLORS["muted"]
    border = COLORS["border"]
    selection = COLORS["selection"]
    selection_hover = COLORS["selection_hover"]
    panel_soft = COLORS["panel_soft"]
    accent = COLORS["accent"]
    accent_strong = COLORS["accent_strong"]

    css = """
    QMainWindow, QDialog, QWidget {
        background-color: __WINDOW__;
        color: __TEXT__;
        font-size: 12px;
    }
    QMenuBar {
        background-color: __WINDOW__;
        color: __TEXT__;
        border: none;
        padding: 0px 4px;
        spacing: 4px;
        min-height: 22px;
        max-height: 22px;
    }
    QMenuBar::item {
        background: transparent;
        padding: 4px 10px;
        margin: 0px;
    }
    QMenuBar::item:selected {
        background: __INPUT__;
        border-radius: 0px;
    }
    QMenu {
        background-color: __PANEL__;
        color: __TEXT__;
        border: 1px solid __BORDER__;
        padding: 4px;
    }
    QMenu::item {
        background: transparent;
        padding: 6px 16px;
        border-radius: 0px;
    }
    QMenu::item:selected {
        background: __SELECTION__;
        color: __TEXT__;
    }
    QMenu::separator {
        height: 1px;
        background: __BORDER__;
        margin: 4px 8px;
    }
    QToolBar {
        background-color: __WINDOW__;
        border: none;
        border-bottom: 1px solid __BORDER__;
        min-height: 30px;
        max-height: 30px;
        spacing: 3px;
        padding: 1px 5px;
    }
    QToolButton {
        background: transparent;
        border: none;
        border-radius: 3px;
        padding: 4px;
        color: __MUTED__;
        min-width: 26px;
        min-height: 26px;
    }
    QToolButton:hover {
        background: __INPUT__;
        color: __TEXT__;
    }
    QToolButton:checked {
        background: __SELECTION__;
        color: __TEXT__;
    }
    QToolButton:disabled {
        color: __MUTED__;
    }
    QDockWidget {
        background-color: __PANEL__;
        border: none;
        border-right: 1px solid __BORDER__;
    }
    QDockWidget::title {
        background-color: __PANEL_HEADER__;
        color: __TEXT__;
        border: none;
        border-bottom: 1px solid __BORDER__;
        padding: 3px 7px;
        font-size: 11px;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    QTabWidget::pane {
        border: none;
        background: __PANEL__;
    }
    QTabBar::tab {
        background: __WINDOW__;
        color: __MUTED__;
        border: none;
        border-bottom: 2px solid transparent;
        padding: 5px 10px;
        min-width: 54px;
    }
    QTabBar::tab:selected {
        color: __TEXT__;
        background: __TAB_ACTIVE__;
        border-bottom-color: __SELECTION__;
    }
    QTabBar::tab:hover:!selected {
        color: __TEXT__;
        background: __INPUT__;
    }
    QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {
        background: __INPUT__;
        border: 1px solid __INPUT_BORDER__;
        border-radius: 2px;
        min-height: 22px;
        padding: 3px 6px;
        color: __TEXT__;
    }
    QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
        border: 1px solid __SELECTION__;
    }
    QPushButton {
        background: __INPUT__;
        border: 1px solid __INPUT_BORDER__;
        border-radius: 3px;
        padding: 3px 9px;
        min-height: 24px;
        color: __TEXT__;
    }
    QPushButton:hover {
        background: __PANEL_SOFT__;
        border-color: __SELECTION__;
    }
    QPushButton:pressed {
        background: __SELECTION__;
    }
    QPushButton:disabled {
        color: __MUTED__;
        background: __PANEL__;
    }
    QTreeWidget, QListWidget {
        background: __PANEL__;
        border: none;
        outline: none;
    }
    QTreeWidget::item {
        padding: 3px 6px;
        border-radius: 0px;
        margin: 0px 2px;
    }
    QTreeWidget::item:selected {
        background: __SELECTION__;
        color: __TEXT__;
    }
    QTreeWidget::item:hover {
        background: __SELECTION_HOVER__;
    }
    QHeaderView::section {
        background: __PANEL_HEADER__;
        color: __MUTED__;
        border: none;
        border-bottom: 1px solid __BORDER__;
        padding: 4px;
    }
    QScrollBar:vertical, QScrollBar:horizontal {
        background: __WINDOW__;
        border: none;
        width: 10px;
        height: 10px;
    }
    QScrollBar::handle:vertical, QScrollBar::handle:horizontal {
        background: __BORDER__;
        border-radius: 5px;
    }
    QScrollBar::handle:vertical:hover, QScrollBar::handle:horizontal:hover {
        background: __MUTED__;
    }
    QLabel#WelcomeTitle {
        color: __ACCENT__;
    }
    QLabel#WelcomeSubtitle {
        color: __MUTED__;
    }
    QLabel#WelcomeSectionTitle {
        color: __TEXT__;
        font-weight: 600;
        font-size: 13px;
    }
    QLabel#WelcomeEmptyLabel {
        color: __MUTED__;
        font-style: italic;
    }
    QWidget#ViewportHeader {
        background: __PANEL_HEADER__;
        border-bottom: 1px solid __BORDER__;
    }
    QLabel#ViewportTitle {
        color: __TEXT__;
        font-size: 12px;
        font-weight: 600;
    }
    QLabel#ViewportGuide {
        color: __MUTED__;
        font-size: 11px;
        padding-left: 10px;
    }
    QListWidget#WelcomeRecentList {
        background: __PANEL__;
        border: 1px solid __BORDER__;
        border-radius: 0px;
    }
    QPushButton#WelcomePrimaryButton {
        background: __ACCENT_STRONG__;
        color: __WINDOW__;
        border: none;
        border-radius: 3px;
        font-weight: 600;
        padding: 5px 12px;
    }
    QPushButton#WelcomePrimaryButton:hover {
        background: __ACCENT__;
    }
    QPushButton#WelcomePrimaryButton:pressed {
        background: __SELECTION_HOVER__;
    }
    QPushButton#WelcomeSecondaryButton {
        background: __INPUT__;
        color: __TEXT__;
        border: 1px solid __INPUT_BORDER__;
        border-radius: 3px;
        padding: 5px 12px;
    }
    QPushButton#WelcomeSecondaryButton:hover {
        background: __PANEL_SOFT__;
        border-color: __SELECTION__;
    }
    QPushButton#WelcomeExampleCard {
        background: __PANEL__;
        border: 1px solid __BORDER__;
        border-radius: 3px;
        padding: 7px 10px;
        text-align: left;
        min-width: 230px;
    }
    QPushButton#WelcomeExampleCard:hover {
        background: __PANEL_SOFT__;
        border-color: __SELECTION__;
    }
    QLabel#InspectorEmptyLabel {
        color: __MUTED__;
        font-style: italic;
    }
    QLabel#ProfilerEmptyLabel {
        color: __MUTED__;
        font-style: italic;
    }
    QLabel#ProfilerMetricName {
        color: __MUTED__;
    }
    QLabel#ProfilerMetricValue {
        color: __TEXT__;
        font-weight: 600;
    }
    QLabel#ProfilerMetricUnit {
        color: __MUTED__;
    }
    """

    css = css.replace("__WINDOW__", window)
    css = css.replace("__PANEL__", panel)
    css = css.replace("__PANEL_HEADER__", panel_header)
    css = css.replace("__TAB_ACTIVE__", tab_active)
    css = css.replace("__INPUT__", input_col)
    css = css.replace("__INPUT_BORDER__", input_border)
    css = css.replace("__TEXT__", text)
    css = css.replace("__MUTED__", muted)
    css = css.replace("__BORDER__", border)
    css = css.replace("__SELECTION__", selection)
    css = css.replace("__SELECTION_HOVER__", selection_hover)
    css = css.replace("__PANEL_SOFT__", panel_soft)
    css = css.replace("__ACCENT__", accent)
    css = css.replace("__ACCENT_STRONG__", accent_strong)

    app.setStyleSheet(css)
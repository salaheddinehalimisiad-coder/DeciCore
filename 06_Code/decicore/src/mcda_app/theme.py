"""Centralized visual design system and QSS tokens for DeciCore."""

from __future__ import annotations

# ── Core palette tokens ────────────────────────────────────────────────────────
BG = "#F7F8FA"
SURFACE = "#FFFFFF"
SUBTLE = "#F1F4F8"

SIDEBAR_BG = "#172033"
SIDEBAR_HOVER = "#212D45"
SIDEBAR_ACTIVE = "#293957"
SIDEBAR_BORDER = "#24314B"
SIDEBAR_TEXT = "#E2E8F0"
SIDEBAR_MUTED = "#94A3B8"

PRIMARY = "#3157C8"
PRIMARY_HOVER = "#2647AC"
PRIMARY_PRESSED = "#1E3A8A"
PRIMARY_TINT = "#EEF2FB"

TEXT = "#202938"
MUTED = "#697586"
BORDER = "#E4E8EF"
BORDER_STRONG = "#CBD3DF"

OK = "#16865A"
OK_BG = "#ECFDF5"
WARNING = "#C58A25"
WARNING_BG = "#FFFBEB"
ERROR = "#D04444"
ERROR_BG = "#FEF2F2"
INFO = "#2B59C3"
INFO_BG = "#EFF4FF"

# ── Backwards-compatible semantic aliases ──────────────────────────────────────
MARINE = PRIMARY
PERVENCHE = "#6482D9"
COPPER = "#C2410C"
PANEL = BG

# Series palette for scientific charts (high-contrast, colorblind-conscious)
CHART_SERIES = (PRIMARY, COPPER, OK, "#7C3AED", "#0E7490", WARNING, "#475569", "#BE185D")
# Rank cell palette: 1st, 2nd, 3rd, 4th, and others
RANK_COLORS = (
    (PRIMARY, "#FFFFFF"),
    ("#5877D4", "#FFFFFF"),
    ("#B8C7F0", TEXT),
    ("#DCE4F8", TEXT),
)
RANK_OTHER = ("#F3F5FA", TEXT)

# ── Typography & spacing tokens ────────────────────────────────────────────────
UI_FONT = "Inter"
UI_FONT_FALLBACK = "Segoe UI"
MONO_FONT = "Cascadia Mono"

RADIUS_SM = "4px"
RADIUS_MD = "6px"
CONTROL_HEIGHT = "30px"

STYLESHEET = f"""
/* Base typography & surfaces */
QWidget {{
    font-family: "{UI_FONT}", "{UI_FONT_FALLBACK}", sans-serif;
    font-size: 9.5pt;
    color: {TEXT};
}}
QMainWindow, QWidget#center {{
    background: {SURFACE};
}}
QScrollArea {{
    border: none;
    background: {SURFACE};
}}

/* Menu bar & menus */
QMenuBar {{
    background: {BG};
    border-bottom: 1px solid {BORDER};
    padding: 2px 6px;
    font-size: 9pt;
}}
QMenuBar::item {{
    padding: 4px 10px;
    border-radius: {RADIUS_SM};
    color: {TEXT};
}}
QMenuBar::item:selected {{
    background: {BORDER};
}}
QMenu {{
    background: {SURFACE};
    border: 1px solid {BORDER_STRONG};
    padding: 4px 0;
}}
QMenu::item {{
    padding: 6px 24px 6px 14px;
}}
QMenu::item:selected {{
    background: {PRIMARY_TINT};
    color: {PRIMARY_PRESSED};
}}
QMenu::separator {{
    height: 1px;
    background: {BORDER};
    margin: 4px 8px;
}}

/* Command toolbar */
QToolBar#mainToolbar {{
    background: {SURFACE};
    border-bottom: 1px solid {BORDER};
    spacing: 4px;
    padding: 5px 10px;
}}
QToolBar#mainToolbar::separator {{
    width: 1px;
    background: {BORDER};
    margin: 4px 6px;
}}
QToolButton {{
    padding: 5px 9px;
    border: 1px solid transparent;
    border-radius: {RADIUS_SM};
    color: {TEXT};
    background: transparent;
}}
QToolButton:hover {{
    background: {SUBTLE};
    border-color: {BORDER};
}}
QToolButton:pressed {{
    background: {BORDER};
}}
QToolButton:disabled {{
    color: #A0AAB8;
}}
QToolButton#primary {{
    background: {PRIMARY};
    color: #FFFFFF;
    border-color: {PRIMARY_HOVER};
    font-weight: 600;
    padding: 5px 12px;
}}
QToolButton#primary:hover {{
    background: {PRIMARY_HOVER};
}}
QToolButton#primary:pressed {{
    background: {PRIMARY_PRESSED};
}}

/* Deep navy collapsible sidebar */
QWidget#sideShell {{
    background: {SIDEBAR_BG};
    border-right: 1px solid {SIDEBAR_BORDER};
}}
QWidget#activityBar {{
    background: #111827;
    border-right: 1px solid {SIDEBAR_BORDER};
}}
QToolButton#activity {{
    border: none;
    border-left: 3px solid transparent;
    padding: 10px 8px;
    border-radius: 0;
    background: transparent;
}}
QToolButton#activity:hover {{
    background: {SIDEBAR_HOVER};
}}
QToolButton#activity:checked {{
    border-left: 3px solid {PRIMARY};
    background: {SIDEBAR_ACTIVE};
}}
QWidget#sidePanel {{
    background: {SIDEBAR_BG};
    border-right: 1px solid {SIDEBAR_BORDER};
}}
QLabel#paneTitle {{
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 0.6px;
    color: {SIDEBAR_MUTED};
    padding: 10px 12px 8px 12px;
    background: {SIDEBAR_BG};
    border-bottom: 1px solid {SIDEBAR_BORDER};
}}
QTreeWidget#explorer {{
    background: {SIDEBAR_BG};
    color: {SIDEBAR_TEXT};
    border: none;
    outline: none;
    padding: 4px 4px;
}}
QTreeWidget#explorer::item {{
    height: 26px;
    padding: 2px 6px;
    border-radius: {RADIUS_SM};
    color: {SIDEBAR_TEXT};
}}
QTreeWidget#explorer::item:hover {{
    background: {SIDEBAR_HOVER};
}}
QTreeWidget#explorer::item:selected {{
    background: {SIDEBAR_ACTIVE};
    color: #FFFFFF;
    font-weight: 600;
}}
QListWidget#sideList {{
    background: {SIDEBAR_BG};
    color: {SIDEBAR_TEXT};
    border: none;
    padding: 4px;
}}
QListWidget#sideList::item {{
    padding: 7px 10px;
    border-radius: {RADIUS_SM};
    color: {SIDEBAR_TEXT};
}}
QListWidget#sideList::item:hover {{
    background: {SIDEBAR_HOVER};
}}
QListWidget#sideList::item:selected {{
    background: {SIDEBAR_ACTIVE};
    color: #FFFFFF;
}}

/* Typography hierarchy */
QLabel#h1 {{
    font-size: 14pt;
    font-weight: 600;
    color: {TEXT};
}}
QLabel#h2 {{
    font-size: 10.5pt;
    font-weight: 600;
    color: {TEXT};
}}
QLabel#sub {{
    font-size: 9pt;
    color: {MUTED};
}}
QLabel#sectionTitle {{
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 0.5px;
    color: {MUTED};
}}
QLabel#brand {{
    font-size: 16pt;
    font-weight: 700;
    color: {TEXT};
}}

/* Inputs & buttons */
QLineEdit, QTextEdit, QPlainTextEdit, QDateEdit, QComboBox, QDoubleSpinBox, QSpinBox {{
    border: 1px solid {BORDER_STRONG};
    border-radius: {RADIUS_SM};
    padding: 5px 8px;
    background: {SURFACE};
    color: {TEXT};
    min-height: 20px;
}}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QDateEdit:focus,
QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {{
    border: 1px solid {PRIMARY};
}}
QLineEdit:disabled, QComboBox:disabled, QDoubleSpinBox:disabled, QSpinBox:disabled {{
    background: {BG};
    color: {MUTED};
}}
QPushButton {{
    border: 1px solid {BORDER_STRONG};
    border-radius: {RADIUS_SM};
    padding: 5px 12px;
    background: {SURFACE};
    color: {TEXT};
    font-weight: 500;
}}
QPushButton:hover {{
    background: {BG};
    border-color: #9AA5B4;
}}
QPushButton:pressed {{
    background: {SUBTLE};
}}
QPushButton:disabled {{
    background: {BG};
    color: #A0AAB8;
    border-color: {BORDER};
}}
QPushButton#primary {{
    background: {PRIMARY};
    color: #FFFFFF;
    border-color: {PRIMARY_HOVER};
    font-weight: 600;
}}
QPushButton#primary:hover {{
    background: {PRIMARY_HOVER};
}}
QPushButton#primary:pressed {{
    background: {PRIMARY_PRESSED};
}}

/* Dashboard buttons */
QPushButton#homeAction {{
    text-align: left;
    padding: 8px 12px;
    border-radius: {RADIUS_SM};
}}
QPushButton#homePrimary {{
    text-align: left;
    padding: 8px 12px;
    background: {PRIMARY};
    color: #FFFFFF;
    border-color: {PRIMARY_HOVER};
    font-weight: 600;
    border-radius: {RADIUS_SM};
}}
QPushButton#homePrimary:hover {{
    background: {PRIMARY_HOVER};
}}
QPushButton#sampleCard {{
    text-align: left;
    padding: 8px 12px;
    border-radius: {RADIUS_SM};
}}
QPushButton#sampleCard:hover {{
    border-color: {PRIMARY};
    background: {PRIMARY_TINT};
}}

/* Tables & headers */
QTableView, QTableWidget {{
    gridline-color: {BORDER};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM};
    background: {SURFACE};
    selection-background-color: {PRIMARY_TINT};
    selection-color: {TEXT};
    alternate-background-color: #FAFBFD;
}}
QHeaderView::section {{
    background: {BG};
    border: none;
    border-right: 1px solid {BORDER};
    border-bottom: 1px solid {BORDER};
    padding: 6px 8px;
    font-weight: 600;
    font-size: 8.5pt;
    color: {MUTED};
}}

/* Tabs */
QTabWidget::pane {{
    border: 1px solid {BORDER};
    border-top: none;
    background: {SURFACE};
}}
QTabBar {{
    background: {BG};
    border-bottom: 1px solid {BORDER};
}}
QTabBar::tab {{
    background: transparent;
    color: {MUTED};
    padding: 7px 14px;
    border-bottom: 2px solid transparent;
    font-weight: 500;
}}
QTabBar::tab:hover {{
    color: {TEXT};
}}
QTabBar::tab:selected {{
    background: {SURFACE};
    color: {PRIMARY};
    border-bottom: 2px solid {PRIMARY};
    font-weight: 600;
}}

/* Optional contextual inspector drawer */
QWidget#inspector {{
    background: {BG};
    border-left: 1px solid {BORDER};
}}
QWidget#inspector QLabel {{
    background: transparent;
}}
QLabel#inspectorTitle {{
    font-size: 8pt;
    font-weight: 600;
    letter-spacing: 0.5px;
    color: {MUTED};
    padding-top: 10px;
}}

/* Status bar */
QStatusBar {{
    background: {SIDEBAR_BG};
    color: {SIDEBAR_TEXT};
    border-top: 1px solid {SIDEBAR_BORDER};
    font-size: 8.5pt;
}}
QStatusBar QLabel {{
    color: {SIDEBAR_TEXT};
    padding: 2px 8px;
}}

/* Validation list & console */
QListWidget#problems {{
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM};
    background: {SURFACE};
}}
QListWidget#problems::item {{
    padding: 4px 8px;
    border-bottom: 1px solid {BORDER};
}}
QUndoView {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM};
}}
QPlainTextEdit#console {{
    font-family: "{MONO_FONT}", Consolas, monospace;
    font-size: 8.5pt;
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM};
}}

/* Compact summary strip & collapsible section */
QFrame#summaryStrip {{
    background: {BG};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_MD};
}}
QFrame#pageDivider {{
    background: {BORDER};
    max-height: 1px;
}}
QToolButton#collapseToggle {{
    font-size: 8.5pt;
    font-weight: 600;
    color: {MUTED};
    padding: 4px 6px;
    border: none;
    text-align: left;
}}
QToolButton#collapseToggle:hover {{
    color: {TEXT};
    background: {SUBTLE};
}}

/* Focus indicators */
*:focus {{
    outline: none;
}}
QPushButton:focus, QToolButton:focus, QCheckBox:focus, QRadioButton:focus {{
    border: 2px solid {PRIMARY};
}}
QTableView:focus, QTreeWidget:focus, QListWidget:focus {{
    border: 1px solid {PRIMARY};
}}
"""

"""Thème visuel de DeciCore, repris des maquettes validées (style logiciel de bureau)."""

MARINE = "#212d74"
PERVENCHE = "#7890cd"
COPPER = "#c2410c"
ERROR = "#b42318"
WARNING = "#8a5a00"
OK = "#1e6b3a"
TEXT = "#1d2129"
MUTED = "#5d6270"
BORDER = "#d6d6cf"
PANEL = "#f4f4f1"
# une couleur par alternative dans les courbes (sensibilité)
CHART_SERIES = (MARINE, COPPER, "#5b7bd5", OK, "#8b8f9c", WARNING, "#7b2d8e", "#0e7490")
# fond / texte des cellules de classement : 1er, 2e, 3e, 4e ; au-delà, RANK_OTHER
RANK_COLORS = ((MARINE, "#ffffff"), ("#5566b0", "#ffffff"), ("#9aa6d6", TEXT), ("#d3d9ee", TEXT))
RANK_OTHER = ("#f0f2f9", TEXT)

UI_FONT = "Segoe UI"
MONO_FONT = "Cascadia Mono"

STYLESHEET = f"""
QWidget {{ font-family: "{UI_FONT}", "IBM Plex Sans", sans-serif; font-size: 10pt; color: {TEXT}; }}
QMainWindow, QWidget#center {{ background: #ffffff; }}
QMenuBar {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; padding: 2px 4px; }}
QMenuBar::item {{ padding: 4px 9px; border-radius: 3px; }}
QMenuBar::item:selected {{ background: #e3e3dc; }}
QMenu {{ background: #ffffff; border: 1px solid {BORDER}; }}
QMenu::item {{ padding: 5px 24px 5px 12px; }}
QMenu::item:selected {{ background: #dfe4f4; color: #141a45; }}
QToolBar {{ background: #fbfbf9; border-bottom: 1px solid {BORDER}; spacing: 2px; padding: 3px 6px; }}
QToolButton {{ padding: 4px 8px; border: 1px solid transparent; border-radius: 3px; }}
QToolButton:hover {{ background: #ecece6; border-color: {BORDER}; }}
QToolButton#primary {{ background: {MARINE}; color: #ffffff; border-color: #1a2460; }}
QToolButton#primary:hover {{ background: #1a2460; }}
QTreeWidget#explorer {{ background: {PANEL}; border: none; border-right: 1px solid {BORDER}; }}
QTreeWidget#explorer::item {{ height: 24px; }}
QTreeWidget#explorer::item:selected {{ background: #dfe4f4; color: #141a45; }}
QLabel#paneTitle {{ font-size: 8pt; font-weight: 600; color: {MUTED}; padding: 8px 10px;
    background: {PANEL}; border-bottom: 1px solid #e0e0d9; }}
QTabWidget::pane {{ border: none; background: #ffffff; }}
QTabBar {{ background: #ecece6; }}
QTabBar::tab {{ background: #ecece6; color: {MUTED}; padding: 7px 14px; border-right: 1px solid {BORDER}; }}
QTabBar::tab:selected {{ background: #ffffff; color: {TEXT}; border-top: 2px solid {MARINE}; }}
QLabel#h1 {{ font-size: 13pt; font-weight: 600; color: #11151c; }}
QLabel#sub {{ color: {MUTED}; }}
QLabel#sectionTitle {{ font-size: 8pt; font-weight: 600; color: {MUTED}; }}
QLineEdit, QTextEdit, QPlainTextEdit, QDateEdit, QComboBox, QDoubleSpinBox {{
    border: 1px solid #c9c9c1; border-radius: 2px; padding: 4px 6px; background: #ffffff; }}
QLineEdit:focus, QTextEdit:focus, QDateEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {{
    border: 1px solid #3b5bdb; }}
QPushButton {{ border: 1px solid #c9c9c1; border-radius: 3px; padding: 5px 12px; background: #ffffff; }}
QPushButton:hover {{ border-color: #8e93a0; }}
QPushButton#primary {{ background: {MARINE}; color: #ffffff; border-color: #1a2460; }}
QPushButton#primary:hover {{ background: #1a2460; }}
QTableView {{ gridline-color: #ebebe6; border: 1px solid #dcdcd5; selection-background-color: #eef1fa;
    selection-color: {TEXT}; alternate-background-color: #fbfbf9; }}
QHeaderView::section {{ background: {PANEL}; border: none; border-right: 1px solid #e0e0d9;
    border-bottom: 1px solid #e0e0d9; padding: 5px 8px; font-weight: 600; color: #4a4f5c; }}
QWidget#inspector {{ background: {PANEL}; border-left: 1px solid {BORDER}; }}
QStatusBar {{ background: {MARINE}; color: #e8ebf7; }}
QStatusBar QLabel {{ color: #e8ebf7; padding: 0 8px; }}
QListWidget#problems {{ border: 1px solid #dcdcd5; }}
QWidget#activityBar {{ background: #1b2152; }}
QToolButton#activity {{ border: none; border-left: 3px solid transparent; padding: 10px; border-radius: 0; }}
QToolButton#activity:hover {{ background: #262e6b; }}
QToolButton#activity:checked {{ border-left: 3px solid #ffffff; background: #262e6b; }}
QWidget#sidePanel {{ background: {PANEL}; border-right: 1px solid {BORDER}; }}
QListWidget#sideList {{ background: {PANEL}; border: none; }}
QListWidget#sideList::item {{ padding: 6px 8px; }}
QListWidget#sideList::item:selected {{ background: #dfe4f4; color: #141a45; }}
QWidget#inspector QLabel {{ background: transparent; }}
QLabel#inspectorTitle {{ font-size: 8pt; font-weight: 600; color: {MUTED}; padding-top: 10px; }}
QUndoView {{ background: #ffffff; border: 1px solid #dcdcd5; }}
QPlainTextEdit#console {{ font-family: "{MONO_FONT}", Consolas, monospace; font-size: 9pt;
    background: #fbfbf9; border: 1px solid #dcdcd5; }}
QPushButton#homeAction {{ text-align: left; padding: 9px 14px; }}
QPushButton#homePrimary {{ text-align: left; padding: 9px 14px; background: {MARINE}; color: #ffffff;
    border-color: #1a2460; }}
QPushButton#homePrimary:hover {{ background: #1a2460; }}
QPushButton#sampleCard {{ text-align: left; padding: 10px 14px; }}
QPushButton#sampleCard:hover {{ border-color: {MARINE}; background: #f5f7fd; }}
QLabel#brand {{ font-size: 22pt; font-weight: 700; color: {MARINE}; }}
QLabel#h2 {{ font-size: 11pt; font-weight: 600; color: #11151c; }}
*:focus {{ outline: none; }}
QPushButton:focus, QToolButton:focus, QCheckBox:focus, QRadioButton:focus {{
    border: 2px solid #3b5bdb; }}
QTableView:focus, QTreeWidget:focus, QListWidget:focus {{ border: 1px solid #3b5bdb; }}
"""

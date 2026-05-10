"""Qt style sheet for the desktop app."""

DARK_THEME = """
QWidget {
    background: #0a0f1c;
    color: #f1f5f9;
    font-family: Segoe UI, Arial;
    font-size: 14px;
}
QFrame#sidebar {
    background: #111827;
    border-right: 1px solid #1e293b;
}
QLabel#logo {
    color: #22d3ee;
    font-size: 22px;
    font-weight: 800;
    padding: 20px;
}
QPushButton#nav {
    background: transparent;
    color: #94a3b8;
    border: 0;
    border-radius: 10px;
    padding: 14px 16px;
    text-align: left;
}
QPushButton#nav:hover {
    background: #243049;
    color: #f1f5f9;
}
QPushButton#nav:checked {
    background: rgba(6, 182, 212, 0.18);
    color: #22d3ee;
    border: 1px solid rgba(6, 182, 212, 0.3);
}
QLabel#title {
    font-size: 30px;
    font-weight: 800;
}
QLabel#subtitle, QLabel#muted {
    color: #94a3b8;
}
QFrame#card, QFrame#resultBlock, QFrame#historyItem {
    background: #1a2234;
    border: 1px solid #1e293b;
    border-radius: 14px;
}
QFrame#resultBlock {
    border-left: 3px solid #06b6d4;
}
QTextEdit, QLineEdit {
    background: #0d1320;
    color: #f1f5f9;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 12px;
}
QTextEdit:focus, QLineEdit:focus {
    border-color: #06b6d4;
}
QPushButton#primary {
    background: #06b6d4;
    color: white;
    border: 0;
    border-radius: 10px;
    padding: 13px 20px;
    font-weight: 700;
}
QPushButton#primary:hover {
    background: #0891b2;
}
QPushButton#secondary {
    background: #243049;
    color: #94a3b8;
    border: 1px solid #334155;
    border-radius: 10px;
    padding: 10px 16px;
}
QScrollArea {
    border: 0;
}
QProgressBar {
    border: 0;
    border-radius: 4px;
    background: #111827;
}
QProgressBar::chunk {
    background: #06b6d4;
}
"""

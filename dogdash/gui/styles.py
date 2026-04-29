DARK_THEME = """
QWidget {
    background-color: #0f0f1a;
    color: #e2e8f0;
    font-family: 'Segoe UI', 'SF Pro Display', Arial, sans-serif;
    font-size: 13px;
}

QLabel#title {
    font-size: 28px;
    font-weight: bold;
    color: #f59e0b;
}

QLabel#subtitle {
    font-size: 13px;
    color: #94a3b8;
}

QLabel#status {
    font-size: 12px;
    color: #94a3b8;
    padding: 4px 0;
}

QLabel#filepath {
    color: #60a5fa;
    font-size: 12px;
}

QLabel#output {
    color: #22c55e;
    font-size: 12px;
}

QPushButton {
    background-color: #f59e0b;
    color: #0f0f1a;
    font-weight: bold;
    padding: 10px 20px;
    border-radius: 8px;
    border: none;
    font-size: 13px;
}

QPushButton:hover {
    background-color: #fbbf24;
}

QPushButton:pressed {
    background-color: #d97706;
}

QPushButton:disabled {
    background-color: #374151;
    color: #6b7280;
}

QPushButton#secondary {
    background-color: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
}

QPushButton#secondary:hover {
    background-color: #334155;
}

QFrame#dropzone {
    background-color: #1a1a2e;
    border: 2px dashed #334155;
    border-radius: 12px;
}

QFrame#dropzone:hover {
    border-color: #f59e0b;
    background-color: #1f1f35;
}

QFrame#card {
    background-color: #1a1a2e;
    border: 1px solid #2d2d44;
    border-radius: 10px;
    padding: 16px;
}

QCheckBox {
    spacing: 8px;
    color: #e2e8f0;
    font-size: 12px;
}

QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid #475569;
    background-color: #1e293b;
}

QCheckBox::indicator:checked {
    background-color: #f59e0b;
    border-color: #f59e0b;
}

QCheckBox::indicator:hover {
    border-color: #f59e0b;
}

QProgressBar {
    height: 8px;
    border: none;
    border-radius: 4px;
    background-color: #1e293b;
    text-align: center;
    font-size: 0px;
}

QProgressBar::chunk {
    border-radius: 4px;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #f59e0b, stop:1 #fbbf24);
}

QTableWidget {
    background-color: #1a1a2e;
    alternate-background-color: #1f1f35;
    gridline-color: #2d2d44;
    border: 1px solid #2d2d44;
    border-radius: 8px;
    selection-background-color: rgba(245, 158, 11, 0.2);
    selection-color: #e2e8f0;
}

QTableWidget::item {
    padding: 6px 10px;
    border: none;
}

QHeaderView::section {
    background-color: #0f0f1a;
    color: #94a3b8;
    font-weight: bold;
    padding: 8px 10px;
    border: none;
    border-bottom: 2px solid #f59e0b;
}

QScrollBar:vertical {
    background: #0f0f1a;
    width: 8px;
    border-radius: 4px;
}

QScrollBar::handle:vertical {
    background: #475569;
    border-radius: 4px;
    min-height: 30px;
}

QScrollBar::handle:vertical:hover {
    background: #64748b;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
}

QScrollBar:horizontal {
    background: #0f0f1a;
    height: 8px;
    border-radius: 4px;
}

QScrollBar::handle:horizontal {
    background: #475569;
    border-radius: 4px;
    min-width: 30px;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
}
"""

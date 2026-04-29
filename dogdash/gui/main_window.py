import sys
import os
from typing import Set

from PyQt5 import QtWidgets, QtCore, QtGui

from dogdash.config import EntityType, ENTITY_DISPLAY, DEFAULT_ENABLED
from dogdash.gui.styles import DARK_THEME
from dogdash.gui.worker import AnonymizeWorker

DOG_ICON_SVG = b"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <circle cx="32" cy="32" r="30" fill="#f59e0b"/>
  <ellipse cx="20" cy="22" rx="8" ry="12" fill="#d97706" transform="rotate(-20 20 22)"/>
  <ellipse cx="44" cy="22" rx="8" ry="12" fill="#d97706" transform="rotate(20 44 22)"/>
  <circle cx="32" cy="36" r="16" fill="#fbbf24"/>
  <circle cx="26" cy="32" r="3" fill="#1a1a2e"/>
  <circle cx="38" cy="32" r="3" fill="#1a1a2e"/>
  <ellipse cx="32" cy="40" rx="5" ry="3" fill="#1a1a2e"/>
  <ellipse cx="32" cy="46" rx="8" ry="3" fill="#fbbf24"/>
</svg>"""


class DropZone(QtWidgets.QFrame):
    file_dropped = QtCore.pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("dropzone")
        self.setAcceptDrops(True)
        self.setMinimumHeight(100)
        self.setMaximumHeight(130)

        layout = QtWidgets.QVBoxLayout(self)
        layout.setAlignment(QtCore.Qt.AlignCenter)

        self.icon_label = QtWidgets.QLabel("\U0001F4C4")
        self.icon_label.setStyleSheet("font-size: 32px; background: transparent; border: none;")
        self.icon_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.icon_label)

        self.text_label = QtWidgets.QLabel("Drop DOCX or PDF here \u2014 or click to browse")
        self.text_label.setStyleSheet("color: #94a3b8; font-size: 13px; background: transparent; border: none;")
        self.text_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(self.text_label)

        self.setCursor(QtCore.Qt.PointingHandCursor)

    def mousePressEvent(self, event):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Document", "",
            "Documents (*.docx *.pdf);;Word (*.docx);;PDF (*.pdf)",
        )
        if path:
            self.file_dropped.emit(path)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if path.lower().endswith((".docx", ".pdf")):
                self.file_dropped.emit(path)
                return


class EntityPanel(QtWidgets.QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.checkboxes = {}

        layout = QtWidgets.QVBoxLayout(self)
        layout.setSpacing(6)

        title = QtWidgets.QLabel("Entity Types")
        title.setStyleSheet("font-weight: bold; font-size: 14px; color: #f59e0b; border: none;")
        layout.addWidget(title)

        grid = QtWidgets.QGridLayout()
        grid.setSpacing(6)

        for i, etype in enumerate(EntityType):
            icon, label, color = ENTITY_DISPLAY[etype]
            cb = QtWidgets.QCheckBox(f" {icon}  {label}")
            cb.setChecked(etype in DEFAULT_ENABLED)
            self.checkboxes[etype] = cb
            grid.addWidget(cb, i // 2, i % 2)

        layout.addLayout(grid)

    def get_enabled(self) -> Set[EntityType]:
        return {et for et, cb in self.checkboxes.items() if cb.isChecked()}


class MainWindow(QtWidgets.QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("\U0001F415 DogDash \u2014 Document Anonymizer")
        self.resize(1100, 780)
        self.setStyleSheet(DARK_THEME)
        self._thread = None
        self._filepath = None
        self._excel_path = None
        self._set_icon()
        self._build_ui()

    def _set_icon(self):
        try:
            pm = QtGui.QPixmap()
            pm.loadFromData(DOG_ICON_SVG, "SVG")
            self.setWindowIcon(QtGui.QIcon(pm))
        except Exception:
            pass

    def _build_ui(self):
        main = QtWidgets.QVBoxLayout(self)
        main.setContentsMargins(24, 20, 24, 20)
        main.setSpacing(14)

        header = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("\U0001F415 DogDash")
        title.setObjectName("title")
        header.addWidget(title)

        subtitle = QtWidgets.QLabel("Ultra-fast document anonymization")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(QtCore.Qt.AlignBottom)
        header.addWidget(subtitle)
        header.addStretch()

        self.excel_btn = QtWidgets.QPushButton("\U0001F4CA Load Excel Lookup")
        self.excel_btn.setObjectName("secondary")
        self.excel_btn.clicked.connect(self._pick_excel)
        header.addWidget(self.excel_btn)
        main.addLayout(header)

        self.drop_zone = DropZone()
        self.drop_zone.file_dropped.connect(self._on_file)
        main.addWidget(self.drop_zone)

        mid = QtWidgets.QHBoxLayout()
        mid.setSpacing(16)

        self.entity_panel = EntityPanel()
        mid.addWidget(self.entity_panel)

        right = QtWidgets.QVBoxLayout()
        right.setSpacing(8)

        self.file_label = QtWidgets.QLabel("No document selected")
        self.file_label.setObjectName("filepath")
        self.file_label.setWordWrap(True)
        right.addWidget(self.file_label)

        self.excel_label = QtWidgets.QLabel("")
        self.excel_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        right.addWidget(self.excel_label)

        self.run_btn = QtWidgets.QPushButton("\u26A1  Anonymize Document")
        self.run_btn.setEnabled(False)
        self.run_btn.clicked.connect(self._run)
        self.run_btn.setMinimumHeight(44)
        right.addWidget(self.run_btn)

        self.progress = QtWidgets.QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        right.addWidget(self.progress)

        self.status = QtWidgets.QLabel("")
        self.status.setObjectName("status")
        right.addWidget(self.status)
        right.addStretch()

        mid.addLayout(right, stretch=1)
        main.addLayout(mid)

        self.table = QtWidgets.QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Type", "Original", "Replacement", "Count"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Interactive)
        self.table.setSortingEnabled(True)
        self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        main.addWidget(self.table, stretch=1)

        bottom = QtWidgets.QHBoxLayout()
        self.out_label = QtWidgets.QLabel("")
        self.out_label.setObjectName("output")
        self.out_label.setWordWrap(True)
        bottom.addWidget(self.out_label, stretch=1)

        self.folder_btn = QtWidgets.QPushButton("\U0001F4C2 Show in Folder")
        self.folder_btn.setObjectName("secondary")
        self.folder_btn.setEnabled(False)
        self.folder_btn.clicked.connect(self._reveal)
        bottom.addWidget(self.folder_btn)
        main.addLayout(bottom)

    def _on_file(self, path: str):
        self._filepath = path
        name = os.path.basename(path)
        self.file_label.setText(f"\U0001F4C4 {name}")
        self.drop_zone.text_label.setText(name)
        self.drop_zone.icon_label.setText("\u2705")
        self.run_btn.setEnabled(True)
        self.status.setText("Ready to anonymize")

    def _pick_excel(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select Excel Lookup", "", "Excel (*.xlsx *.xls)",
        )
        if path:
            self._excel_path = path
            self.excel_label.setText(f"\U0001F4CA {os.path.basename(path)}")

    def _run(self):
        if not self._filepath:
            return
        self.run_btn.setEnabled(False)
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        self.folder_btn.setEnabled(False)
        self.out_label.setText("")
        self.progress.setValue(0)
        enabled = self.entity_panel.get_enabled()

        self._thread = QtCore.QThread(self)
        self._worker = AnonymizeWorker(
            self._filepath, enabled,
            excel_path=self._excel_path,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.failed.connect(self._on_failed)
        self._worker.finished.connect(lambda *_: self._thread.quit())
        self._worker.failed.connect(lambda *_: self._thread.quit())
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_progress(self, pct: int, msg: str):
        self.progress.setValue(pct)
        self.status.setText(msg)

    def _on_finished(self, out_path: str, rows):
        self._populate(rows)
        self.status.setText(f"\u2705 Saved: {os.path.basename(out_path)}")
        self.out_label.setText(out_path)
        self.folder_btn.setEnabled(True)
        self.table.setSortingEnabled(True)
        self.run_btn.setEnabled(True)

    def _on_failed(self, err: str):
        self.status.setText(f"\u274C {err}")
        QtWidgets.QMessageBox.critical(self, "Error", err)
        self.run_btn.setEnabled(True)
        self.table.setSortingEnabled(True)

    def _reveal(self):
        path = self.out_label.text().strip()
        if path:
            folder = os.path.dirname(os.path.abspath(path))
            if sys.platform.startswith("win"):
                os.startfile(folder)
            elif sys.platform == "darwin":
                QtCore.QProcess.startDetached("open", [folder])
            else:
                QtCore.QProcess.startDetached("xdg-open", [folder])

    def _populate(self, rows):
        self.table.setRowCount(len(rows))
        for r, (typ, orig, repl, cnt) in enumerate(rows):
            self.table.setItem(r, 0, QtWidgets.QTableWidgetItem(typ))
            self.table.setItem(r, 1, QtWidgets.QTableWidgetItem(orig))
            self.table.setItem(r, 2, QtWidgets.QTableWidgetItem(repl))
            item = QtWidgets.QTableWidgetItem(str(cnt))
            item.setTextAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            self.table.setItem(r, 3, item)

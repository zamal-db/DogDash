from typing import Set, Optional, List, Tuple

from PyQt5 import QtCore

from dogdash.config import EntityType
from dogdash.core.anonymizer import DogDashAnonymizer


class AnonymizeWorker(QtCore.QObject):
    progress = QtCore.pyqtSignal(int, str)
    finished = QtCore.pyqtSignal(str, list)
    failed = QtCore.pyqtSignal(str)

    def __init__(
        self,
        filepath: str,
        enabled_types: Set[EntityType],
        excel_path: Optional[str] = None,
        prefer_de: bool = True,
    ):
        super().__init__()
        self.filepath = filepath
        self.enabled_types = enabled_types
        self.excel_path = excel_path
        self.prefer_de = prefer_de

    @QtCore.pyqtSlot()
    def run(self):
        try:
            anon = DogDashAnonymizer(
                enabled_types=self.enabled_types,
                excel_path=self.excel_path,
                prefer_de=self.prefer_de,
            )

            def on_progress(pct, msg):
                self.progress.emit(pct, msg)

            out_path, rows = anon.process(self.filepath, progress_fn=on_progress)
            self.finished.emit(out_path, rows)
        except Exception as e:
            self.failed.emit(str(e))
